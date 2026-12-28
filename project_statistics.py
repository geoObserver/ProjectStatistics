# -*- coding: utf-8 -*-
"""
geoObserver – Projektstatistik / Project Statistics

Erstellt eine Übersicht über Layer, Sichtbarkeit, Datenquellen und Gruppen
im aktuellen QGIS-Projekt.

Kompatibel mit QGIS 3 / Qt5 und Qt6.
Autor: Mike Elstermann (#geoObserver)
"""

import csv
import os

from qgis.core import QgsProject, QgsMapLayerType, QgsLayerTreeGroup
from qgis.PyQt import QtCore, QtGui, QtWidgets


# geoObserver-Farbpalette
COLOR_BLUE = "#3C68A4"
COLOR_DARK_BLUE = "#24466F"
COLOR_WHITE = "#FFFFFF"
COLOR_TEXT = "#202020"
COLOR_ALTERNATE = "#EAF0F8"
COLOR_GRID = "#C8D2E0"


TEXT = {
    "de": {
        "action": "Projektstatistik",
        "window_title": "Projektstatistik",
        "heading": "Projektstatistik",
        "subtitle": "Übersicht über die Layer des aktuellen QGIS-Projekts",
        "columns": ["Gesamt", "Vektorlayer", "Rasterlayer"],
        "criteria": [
            "Anzahl Layer",
            "Anzahl sichtbarer Layer",
            "Anzahl nicht sichtbarer Layer",
            "Anzahl markierter Layer",
            "Anzahl temporärer Layer",
            "Anzahl ungültiger Layer",
            "Layer mit WMS-Diensten",
            "Layer mit WFS-Diensten",
            "Layer mit XYZ-Diensten",
            "Anzahl unterschiedlicher Datenquellen",
            "Anzahl doppelter Layer",
        ],
        "groups": "Layergruppen",
        "group_count": "Anzahl Gruppen",
        "empty_groups": "Leere Gruppen",
        "export": "CSV exportieren ...",
        "close": "Schließen",
        "file_dialog": "Projektstatistik exportieren",
        "file_name": "QGIS_Projektstatistik.csv",
        "file_filter": "CSV-Dateien (*.csv)",
        "success_title": "CSV-Export",
        "success": "Die Projektstatistik wurde erfolgreich exportiert.",
        "error_title": "Exportfehler",
        "csv_criterion": "Kriterium",
    },
    "en": {
        "action": "Project Statistics",
        "window_title": "Project Statistics",
        "heading": "Project Statistics",
        "subtitle": "Overview of the layers in the current QGIS project",
        "columns": ["Total", "Vector layers", "Raster layers"],
        "criteria": [
            "Number of layers",
            "Visible layers",
            "Non-visible layers",
            "Selected layers",
            "Temporary layers",
            "Invalid layers",
            "Layers with WMS services",
            "Layers with WFS services",
            "Layers with XYZ services",
            "Distinct data sources",
            "Duplicate layers",
        ],
        "groups": "Layer groups",
        "group_count": "Number of groups",
        "empty_groups": "Empty groups",
        "export": "Export CSV ...",
        "close": "Close",
        "file_dialog": "Export project statistics",
        "file_name": "QGIS_Project_Statistics.csv",
        "file_filter": "CSV files (*.csv)",
        "success_title": "CSV export",
        "success": "Project statistics were successfully exported.",
        "error_title": "Export error",
        "csv_criterion": "Criterion",
    },
}


def _qt_enum(owner, nested, name):
    """Return a Qt enum in a way that works with Qt5 and Qt6."""
    enum_class = getattr(owner, nested, None)
    if enum_class is not None:
        return getattr(enum_class, name)
    return getattr(owner, name)


class GeoObserverProjectStatistics:
    """QGIS plugin entry point."""

    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.toolbar = None
        self.toolbar_created = False

    def initGui(self):
        icon_path = os.path.join(os.path.dirname(__file__), "icon.svg")
        action_class = getattr(QtWidgets, "QAction", None)
        if action_class is None:
            action_class = QtGui.QAction
        self.action = action_class(
            QtGui.QIcon(icon_path),
            self._text()["action"],
            self.iface.mainWindow(),
        )
        self.action.setToolTip(self._text()["action"])
        self.action.triggered.connect(self.show_statistics)
        self.iface.addPluginToMenu("&geoObserver", self.action)

        # Reuse the shared geoObserver toolbar, or create it if it does not exist.
        main_window = self.iface.mainWindow()
        self.toolbar = main_window.findChild(QtWidgets.QToolBar, "geoObserverTools")
        if self.toolbar is None:
            self.toolbar = main_window.addToolBar("geoObserverTools")
            self.toolbar.setObjectName("geoObserverTools")
            self.toolbar_created = True
        self.toolbar.addAction(self.action)

    def unload(self):
        if self.action is not None:
            self.iface.removePluginMenu("&geoObserver", self.action)
            if self.toolbar is not None:
                self.toolbar.removeAction(self.action)
            self.action = None

        # Remove only a toolbar created by this plugin and only if it is still empty.
        if self.toolbar is not None and self.toolbar_created:
            if not self.toolbar.actions():
                self.iface.mainWindow().removeToolBar(self.toolbar)
                self.toolbar.deleteLater()
        self.toolbar = None
        self.toolbar_created = False

    @staticmethod
    def _text():
        locale_name = QtCore.QLocale.system().name().lower()
        language = "de" if locale_name.startswith("de") else "en"
        return TEXT[language]

    def show_statistics(self):
        t = self._text()
        project = QgsProject.instance()
        root = project.layerTreeRoot()
        layers = list(project.mapLayers().values())
        nodes = root.findLayers()

        node_map = {}
        for node in nodes:
            node_map.setdefault(node.layerId(), []).append(node)

        selected_ids = {
            layer.id() for layer in self.iface.layerTreeView().selectedLayers()
        }

        def effectively_visible(node):
            current = node
            while current is not None:
                if not current.isVisible():
                    return False
                current = current.parent()
            return True

        visible_ids = set()
        for layer in layers:
            for node in node_map.get(layer.id(), []):
                if effectively_visible(node):
                    visible_ids.add(layer.id())
                    break

        def category(layer):
            if layer.type() == QgsMapLayerType.VectorLayer:
                return "vector"
            if layer.type() == QgsMapLayerType.RasterLayer:
                return "raster"
            return "other"

        def provider(layer):
            return (layer.providerType() or "").lower()

        def is_xyz(layer):
            source = (layer.source() or "").lower()
            return provider(layer) == "wms" and (
                "type=xyz" in source or "type%3dxyz" in source
            )

        def is_wms(layer):
            return provider(layer) == "wms" and not is_xyz(layer)

        def is_wfs(layer):
            return provider(layer) == "wfs"

        def is_temporary(layer):
            return provider(layer) == "memory"

        def source_key(layer):
            return provider(layer), layer.source()

        criteria = t["criteria"]
        columns = t["columns"]
        stats = {criterion: {column: 0 for column in columns} for criterion in criteria}
        source_sets = {column: set() for column in columns}

        # Criterion positions are kept separate from translated display labels.
        idx = {
            "all": 0, "visible": 1, "invisible": 2, "selected": 3,
            "temporary": 4, "invalid": 5, "wms": 6, "wfs": 7,
            "xyz": 8, "sources": 9, "duplicates": 10,
        }

        def add_count(index, layer):
            criterion = criteria[index]
            stats[criterion][columns[0]] += 1
            if category(layer) == "vector":
                stats[criterion][columns[1]] += 1
            elif category(layer) == "raster":
                stats[criterion][columns[2]] += 1

        # Duplicate definition: same provider and complete source URI.
        # The first occurrence is the original; every further occurrence is
        # counted as one duplicate layer.
        seen_sources = set()
        duplicate_layer_ids = set()
        for layer in layers:
            key = source_key(layer)
            if key in seen_sources:
                duplicate_layer_ids.add(layer.id())
            else:
                seen_sources.add(key)

        for layer in layers:
            add_count(idx["all"], layer)
            if layer.id() in duplicate_layer_ids:
                add_count(idx["duplicates"], layer)

            if layer.id() in visible_ids:
                add_count(idx["visible"], layer)
            else:
                add_count(idx["invisible"], layer)

            if layer.id() in selected_ids:
                add_count(idx["selected"], layer)
            if is_temporary(layer):
                add_count(idx["temporary"], layer)
            if not layer.isValid():
                add_count(idx["invalid"], layer)
            if is_wms(layer):
                add_count(idx["wms"], layer)
            if is_wfs(layer):
                add_count(idx["wfs"], layer)
            if is_xyz(layer):
                add_count(idx["xyz"], layer)

            source_sets[columns[0]].add(source_key(layer))
            if category(layer) == "vector":
                source_sets[columns[1]].add(source_key(layer))
            elif category(layer) == "raster":
                source_sets[columns[2]].add(source_key(layer))

        for column in columns:
            stats[criteria[idx["sources"]]][column] = len(source_sets[column])

        group_total = 0
        empty_groups = 0

        def count_groups(group):
            nonlocal group_total, empty_groups
            for child in group.children():
                if isinstance(child, QgsLayerTreeGroup):
                    group_total += 1
                    if len(child.findLayers()) == 0:
                        empty_groups += 1
                    count_groups(child)

        count_groups(root)

        dialog = QtWidgets.QDialog(self.iface.mainWindow())
        dialog.setWindowTitle(t["window_title"])
        dialog.setWindowModality(
            _qt_enum(QtCore.Qt, "WindowModality", "ApplicationModal")
        )
        dialog.setMinimumWidth(850)

        layout = QtWidgets.QVBoxLayout(dialog)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        heading = QtWidgets.QLabel(
            "<b>{}</b><br>{}".format(t["heading"], t["subtitle"])
        )
        heading.setStyleSheet(
            "QLabel { font-size: 14px; color: %s; padding-bottom: 5px; }"
            % COLOR_DARK_BLUE
        )
        layout.addWidget(heading)

        table = QtWidgets.QTableWidget(len(criteria), len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.setVerticalHeaderLabels(criteria)
        table.setAlternatingRowColors(True)
        table.setStyleSheet("""
            QTableWidget {
                alternate-background-color: %s;
                background-color: %s;
                gridline-color: %s;
                color: %s;
                selection-background-color: %s;
                selection-color: %s;
            }
            QHeaderView::section {
                background-color: %s;
                color: %s;
                font-weight: bold;
                padding: 7px;
                border: 1px solid %s;
            }
            QTableWidget::item { padding: 5px; }
            QTableCornerButton::section {
                background-color: %s;
                border: 1px solid %s;
            }
        """ % (
            COLOR_ALTERNATE, COLOR_WHITE, COLOR_GRID, COLOR_TEXT,
            COLOR_BLUE, COLOR_WHITE, COLOR_BLUE, COLOR_WHITE,
            COLOR_WHITE, COLOR_BLUE, COLOR_WHITE
        ))
        table.setEditTriggers(
            _qt_enum(QtWidgets.QAbstractItemView, "EditTrigger", "NoEditTriggers")
        )
        table.setSelectionMode(
            _qt_enum(QtWidgets.QAbstractItemView, "SelectionMode", "NoSelection")
        )
        table.horizontalHeader().setSectionResizeMode(
            _qt_enum(QtWidgets.QHeaderView, "ResizeMode", "Stretch")
        )
        table.verticalHeader().setSectionResizeMode(
            _qt_enum(QtWidgets.QHeaderView, "ResizeMode", "Fixed")
        )
        table.verticalHeader().setDefaultSectionSize(32)

        alignment = _qt_enum(QtCore.Qt, "AlignmentFlag", "AlignCenter")
        for row, criterion in enumerate(criteria):
            for col, column in enumerate(columns):
                item = QtWidgets.QTableWidgetItem(str(stats[criterion][column]))
                item.setTextAlignment(alignment)
                table.setItem(row, col, item)

        # Ensure the complete table is visible without an internal scrollbar.
        table_height = (
            table.horizontalHeader().sizeHint().height()
            + table.rowCount() * table.verticalHeader().defaultSectionSize()
            + 2 * table.frameWidth()
        )
        table.setMinimumHeight(table_height)
        table.setMaximumHeight(table_height)
        layout.addWidget(table)

        group_box = QtWidgets.QGroupBox(t["groups"])
        group_box.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: %s;
                border: 1px solid %s;
                border-radius: 5px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                color: %s;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
        """ % (COLOR_TEXT, COLOR_GRID, COLOR_DARK_BLUE))
        group_layout = QtWidgets.QHBoxLayout(group_box)
        group_layout.addWidget(QtWidgets.QLabel(
            "{}: <b>{}</b>".format(t["group_count"], group_total)
        ))
        group_layout.addWidget(QtWidgets.QLabel(
            "{}: <b>{}</b>".format(t["empty_groups"], empty_groups)
        ))
        group_layout.addStretch()
        layout.addWidget(group_box)

        def export_csv():
            filename, _ = QtWidgets.QFileDialog.getSaveFileName(
                dialog, t["file_dialog"], t["file_name"], t["file_filter"]
            )
            if not filename:
                return
            if not filename.lower().endswith(".csv"):
                filename += ".csv"
            try:
                with open(filename, "w", newline="", encoding="utf-8-sig") as csv_file:
                    writer = csv.writer(csv_file, delimiter=";")
                    writer.writerow([t["csv_criterion"]] + columns)
                    for criterion in criteria:
                        writer.writerow([criterion] + [stats[criterion][c] for c in columns])
                    writer.writerow([])
                    writer.writerow([t["group_count"], group_total])
                    writer.writerow([t["empty_groups"], empty_groups])
            except Exception as error:
                QtWidgets.QMessageBox.critical(dialog, t["error_title"], str(error))
            else:
                QtWidgets.QMessageBox.information(dialog, t["success_title"], t["success"])

        button_layout = QtWidgets.QHBoxLayout()
        export_button = QtWidgets.QPushButton(t["export"])
        export_button.setStyleSheet("""
            QPushButton {
                background-color: %s;
                color: %s;
                padding: 7px 14px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: %s; }
        """ % (COLOR_BLUE, COLOR_WHITE, COLOR_DARK_BLUE))
        export_button.clicked.connect(export_csv)

        close_button = QtWidgets.QPushButton(t["close"])
        close_button.setStyleSheet("""
            QPushButton {
                color: %s;
                padding: 7px 14px;
                border: 1px solid %s;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: %s; }
        """ % (COLOR_DARK_BLUE, COLOR_GRID, COLOR_ALTERNATE))
        close_button.clicked.connect(dialog.accept)

        button_layout.addWidget(export_button)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)

        # Calculate the required dialog height from all widgets so every
        # statistics row is visible immediately, without scrolling.
        dialog.adjustSize()
        required_size = dialog.sizeHint()
        dialog.resize(max(850, required_size.width()), required_size.height())
        dialog.setMinimumSize(850, required_size.height())

        # exec() in Qt6, exec_() in Qt5
        if hasattr(dialog, "exec"):
            dialog.exec()
        else:
            dialog.exec_()
