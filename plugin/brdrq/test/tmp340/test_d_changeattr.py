from ..utilities import get_qgis_app
get_qgis_app()
from qgis.core import QgsVectorLayer
from .helpers import write_gpkg

def test_changeattr():
    uri = write_gpkg()
    lyr = QgsVectorLayer(uri, "c", "ogr")
    idx = lyr.fields().indexFromName("brdrq_id")
    changes = {f.id(): {idx: "z"} for f in lyr.getFeatures()}
    assert lyr.dataProvider().changeAttributeValues(changes)
    del lyr
