from ..utilities import get_qgis_app
get_qgis_app()
from qgis.core import QgsVectorLayer
from .helpers import write_gpkg

def test_open():
    uri = write_gpkg()
    lyr = QgsVectorLayer(uri, "c", "ogr")
    assert lyr.isValid()
    assert len(list(lyr.getFeatures())) == 3
    del lyr
