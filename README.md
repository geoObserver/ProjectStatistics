Project Statistics v1.2.1
==============================

Installation
------------
1. QGIS öffnen.
2. Plugins > Plugins verwalten und installieren ... öffnen.
3. ZIP-Datei über "Aus ZIP installieren" auswählen.
4. Plugin "Project Statistics" aktivieren.

Aufruf
------
Das Plugin ist im Menü "Plugins > geoObserver" und als Symbol in der
Plugin-Werkzeugleiste verfügbar.

Sprache
-------
Die Oberfläche verwendet Deutsch, wenn die Systemsprache mit "de" beginnt.
Bei allen anderen Systemspracheinstellungen wird Englisch verwendet.

Hinweise zur Statistik
----------------------
- Es werden registrierte Projektlayer gezählt.
- Die Sichtbarkeit berücksichtigt die Sichtbarkeit übergeordneter Gruppen.
- Markierte Layer sind die im Layerfenster ausgewählten Layer.
- Unterschiedliche Datenquellen werden anhand von Provider und vollständiger
  Datenquellen-URI unterschieden.
- Temporäre Layer werden anhand des Providers "memory" erkannt.
- Ungültige Layer werden über QgsMapLayer.isValid() erkannt.
- WMS/WFS/XYZ werden anhand des Provider-Typs und bei XYZ zusätzlich anhand
  der Provider-URI erkannt. Abweichende URI-Formate können eine Anpassung
  der XYZ-Erkennung erfordern.
- Geometrien werden nicht auf topologische Fehler geprüft.

Autor
-----
Mike Elstermann (#geoObserver)
https://geoobserver.de/qgis-plugins/


Werkzeugleiste / Toolbar
------------------------
Das Plugin fügt seine Schaltfläche in die QGIS-Werkzeugleiste mit dem
objectName "geoObserverTools" ein. Existiert diese Werkzeugleiste bereits,
wird sie wiederverwendet. Andernfalls legt das Plugin sie an.

Beim Deaktivieren entfernt das Plugin nur seine eigene Schaltfläche. Eine
von ihm angelegte Werkzeugleiste wird nur entfernt, wenn sie danach leer ist.
So können weitere geoObserver-Plugins dieselbe Werkzeugleiste verwenden.

Doppelte Layer
--------------
Doppelte Layer werden anhand derselben Kombination aus Provider-Typ und
vollständiger Datenquellen-URI erkannt. Das erste Vorkommen gilt als Original;
jedes weitere Vorkommen wird als ein doppelter Layer gezählt. Der Wert wird
in der Spalte Gesamt sowie – falls zutreffend – in Vektorlayer oder Rasterlayer
ausgewiesen und auch in den CSV-Export übernommen.

Unterschiedliche Layer, die dieselbe Datei oder Datenbankverbindung, aber
unterschiedliche Tabellen/Unterlayer verwenden, gelten nicht als Duplikate.
