"""Full correction test, but without the atexit exitQgis()."""
from ..utilities import get_qgis_app
get_qgis_app(cleanup=False)
from ..test_correction_layer import TestCorrectionLayerMixedGeometry  # noqa
