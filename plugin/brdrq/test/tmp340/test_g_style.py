from ..utilities import get_qgis_app
get_qgis_app()
from qgis.core import QgsVectorLayer
from .helpers import write_gpkg

def test_style():
    from ...brdrq_utils import style_outputlayer, BRDRQ_STATE_FIELDNAME
    uri = write_gpkg()
    lyr = QgsVectorLayer(uri, "c", "ogr")
    style_outputlayer(lyr, "brdrq_id")
    del lyr
