"""Cell metadata lookups and the default mixing matrix."""

import pandas as pd
import pytest
from sidus.shared._constants import MIFDEFCONST

from astropathdb.logging.exceptions import AstroPathTypeError


@pytest.fixture
def layered_cellmeta(offline_astrodb):
    """Build the cellmeta of an offline database whose merge config has ``n_layers`` layers."""

    def build(n_layers):
        targets = ["DNA", "PDL1", "CD8", "FoxP3", "Sox10/S100", "PD1", "CD163", "NA"]
        opals = ["DAPI", "520", "540", "570", "620", "650", "690", "AF"]
        layers = range(1, n_layers + 1)
        mergeconfig = pd.DataFrame(
            {
                "batchid": [batchid for batchid in (3, 5) for _ in layers],
                "layer": list(layers) * 2,
                "target": targets[:n_layers] * 2,
                "imageqa": ["Tumor" if layer == 5 else "NA" for layer in layers] * 2,
                "opal": opals[:n_layers] * 2,
                "color": "#000000",
            }
        )
        phenotypes = ["Other", "CD8", "FoxP3", "Tumor", "CD163", "FoxP3CD8"]
        colors = ["#888888FF", "#EE4035FF", "#F4E76FFF", "#F37736FF", "#B361B4FF", "#F193D2FF"]
        db, _ = offline_astrodb()
        db.cellmeta.mergeconfig = mergeconfig
        db.cellmeta.phenotype = pd.DataFrame({"phenotype": phenotypes, "color": colors})
        return db.cellmeta

    return build


class TestCellMeta:
    """Cell metadata colors the merge config and maps phenotypes to ptypes."""

    def test_default_mixing_matrix_colors_layers_when_sidus_has_one(self, layered_cellmeta):
        """The default matrix is the one sidus has for the layers in the merge config."""
        cellmeta = layered_cellmeta(8)
        cellmeta.mixing_matrix = "default"
        expected = MIFDEFCONST.MIXING_MATRIX[8]
        assert (
            cellmeta.mergeconfig["color"].tolist()
            == [expected[layer] for layer in range(1, 9)] * 2
        )
        #
        # DNA is layer 1, CD8 layer 3, FoxP3 layer 4, the tumor target layer 5 and CD163
        # layer 7; the FoxP3CD8 phenotype has no layer and keeps its color.
        phenotype_colors = cellmeta.phenotype.set_index("phenotype")["color"].to_dict()
        assert phenotype_colors == {
            "Other": expected[1] + "FF",
            "CD8": expected[3] + "FF",
            "FoxP3": expected[4] + "FF",
            "Tumor": expected[5] + "FF",
            "CD163": expected[7] + "FF",
            "FoxP3CD8": "#F193D2FF",
        }

    def test_default_mixing_matrix_raises_when_sidus_has_none(self, layered_cellmeta):
        """A merge config with a number of layers that sidus has no matrix for raises."""
        cellmeta = layered_cellmeta(6)
        with pytest.raises(ValueError, match="No default mixing matrix for 6 image layers"):
            cellmeta.mixing_matrix = "default"
        assert (cellmeta.mergeconfig["color"] == "#000000").all()

    def test_ptype_and_phenotype_round_trip_when_looked_up(self, astrodb_wsi02):
        """``get_phenotype`` and ``get_ptype`` map a ptype and its phenotype to each other."""
        assert astrodb_wsi02.cellmeta.get_phenotype(1) == "CD8"
        assert astrodb_wsi02.cellmeta.get_ptype("CD8") == 1

    @pytest.mark.parametrize(
        ("lookup", "value", "fragment"),
        [
            ("get_phenotype", "CD8", "for 'ptype'"),
            ("get_ptype", 1, "for 'phenotype'"),
            ("get_exprphenotype", 1, "for 'phenotype'"),
        ],
        ids=["get_phenotype_str", "get_ptype_int", "get_exprphenotype_int"],
    )
    def test_lookup_raises_when_given_other_id(self, offline_astrodb, lookup, value, fragment):
        """A phenotype lookup given a ptype, or a ptype lookup given a phenotype, raises."""
        db, _ = offline_astrodb()
        with pytest.raises(AstroPathTypeError, match=fragment):
            getattr(db.cellmeta, lookup)(value)
