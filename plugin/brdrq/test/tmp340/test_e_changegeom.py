from ..utilities import get_qgis_app
get_qgis_app()
from qgis.core import QgsGeometry, QgsVectorLayer
from .helpers import write_gpkg

def test_changegeom():
    uri = write_gpkg()
    lyr = QgsVectorLayer(uri, "c", "ogr")
    g = QgsGeometry.fromWkt("POLYGON((0 0,5 0,5 5,0 5,0 0))")
    changes = {f.id(): g for f in lyr.getFeatures()}
    assert lyr.dataProvider().changeGeometryValues(changes)
    del lyr
