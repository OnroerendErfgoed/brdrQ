"""Temporary helpers for the #340 bisect. Removed before merge."""
import tempfile
import os

from qgis.core import QgsFeature, QgsField, QgsGeometry, QgsVectorLayer


def memory_layer():
    from ...brdrq_utils import qgs_field_type_string

    lyr = QgsVectorLayer("Polygon?crs=EPSG:31370", "thematic", "memory")
    pr = lyr.dataProvider()
    pr.addAttributes([QgsField("brdrq_id", qgs_field_type_string())])
    lyr.updateFields()
    feats = []
    for i, x in enumerate((0, 20, 40), start=1):
        f = QgsFeature(lyr.fields())
        f.setAttribute("brdrq_id", str(i))
        f.setGeometry(QgsGeometry.fromWkt(f"POLYGON(({x} 0,{x+9} 0,{x+9} 9,{x} 9,{x} 0))"))
        feats.append(f)
    pr.addFeatures(feats)
    return lyr


def write_gpkg():
    from ...brdrq_utils import save_layer_to_gpkg

    folder = tempfile.mkdtemp(prefix="brdrq_340_")
    path = os.path.join(folder, "t.gpkg")
    lyr = memory_layer()
    res = save_layer_to_gpkg(lyr, path, "CORR")
    print("writer result", res)
    return res[2] + "|layername=" + res[3]
