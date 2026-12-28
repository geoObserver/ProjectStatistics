# -*- coding: utf-8 -*-

def classFactory(iface):
    from .project_statistics import GeoObserverProjectStatistics
    return GeoObserverProjectStatistics(iface)
