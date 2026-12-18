from ..utilities import get_qgis_app
get_qgis_app()
from qgis.core import QgsField, QgsVectorLayer
from .helpers import write_gpkg

def test_addattr():
    from ...brdrq_utils import qgs_field_type_string
    uri = write_gpkg()
    lyr = QgsVectorLayer(uri, "c", "ogr")
    assert lyr.dataProvider().addAttributes([QgsField("x", qgs_field_type_string())])
    lyr.updateFields()
    del lyr
