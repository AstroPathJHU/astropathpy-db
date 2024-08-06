"""
Basic database utilities for setting a wsi access point
"""

from collections.abc import Mapping
from typing import Any, Union, Iterable

import numpy
from pandas import DataFrame

from ...shared._constants import APDBTCONST, APDBREF, DCONST
from ...shared.utils.sciserver import SciBase


class WsiMirrorBase(SciBase):  # pylint: disable=too-few-public-methods
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    mirror_name = None
    mirrored_tables = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__slots__ = self.mirrored_tables
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def _database_setter(self, value):
        super()._database_setter(value)
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def __getattribute__(self, name):
        #
        if (
            object.__getattribute__(self, name) is None
            and name in self.mirrored_tables
        ):
            setattr(self, name, self.get_sql_table(name))
        return object.__getattribute__(self, name)


class CellMeta(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with cell type metadata information,
    allowing reference to them as class properties.
    """

    mirror_name = "CellMeta"
    mirrored_tables = (
        "batch",
        "boundarytype",
        "exprmarkers",
        "exprphenotype",
        "mergeconfig",
        "phenotype",
    )

    @property
    def mixing_matrix(self):
        """
        A ``layerx3`` matrix for converting images to rgb.

        By default the mixing matrix in the
        ref:`mergeconfig<mergeconfig_schema>` table will be used. The matrix
        can be changed by passing either 'default' or a mapping of
        ``{layer: hex color}`` to the property. If input ``mixing_matrix``
        is set to 'default', it will use the mixing matrix for the
        foundational AstroPath paper published in *Science, 2021*. If a
        mapping for a matrix is supplied the ``mixing_matrix``, that mapping
        will be applied to the :ref:`mergeconfig<mergeconfig_schema>` table
        stored in the :attr:`~.WsiMirror.cellmeta` property and used for
        visualization.

        Note:
            The mixing matrix will default back to the database mixing matrix
            if the :attr:`~.SciBase.database` is updated.
        """
        hexcolors_df = self.mergeconfig[
            self.mergeconfig[APDBTCONST.BATCHID]
            == self.mergeconfig[APDBTCONST.BATCHID].min()
        ]
        #
        m = numpy.zeros((len(hexcolors_df), 3))
        #
        for n in numpy.arange(len(hexcolors_df)):
            c1 = hexcolors_df[APDBTCONST.COLOR].iloc[n][1:]
            for a in range(3):
                idx = 2 * a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        return m / 256

    @mixing_matrix.setter
    def mixing_matrix(self, value: Union[str, Mapping[str, Any]]):
        #
        if value is None:
            setattr(self, "mergeconfig", None)
            self.set_ptype_colors()
            return
        #
        if isinstance(value, str) and value == DCONST.DEFAULT_ID:
            value = APDBREF.MIXING_MATRIX
        #
        self.mergeconfig[APDBTCONST.COLOR] = self.mergeconfig[
            APDBTCONST.LAYER
        ].map(value)
        #
        self.set_ptype_colors()

    def set_ptype_colors(self):
        """
        Set the ptype colors to the mixing matrix colors
        """
        filtered_config = self._filtered_mergeconfig
        filtered_config["phenotype"] = filtered_config["target"]
        filtered_config.loc[
            filtered_config["imageqa"] == "Tumor", "phenotype"
        ] = "Tumor"
        filtered_config.loc[
            filtered_config["phenotype"] == "DNA", "phenotype"
        ] = "Other"
        cmap = self.phenotype["phenotype"].map(
            filtered_config.set_index("phenotype")["color"]
        )
        self.phenotype["color"] = cmap.fillna(self.phenotype["color"].str[:-2])
        self.phenotype["color"] = self.phenotype["color"] + "FF"

    @property
    def expression_columns(self) -> list:
        """
        Get the target expression column names from mergeconfig for celltag.
        """
        filtered_mergeconfig = self._filtered_mergeconfig

        def merge_and_clean(compartment, opal):
            merged = f"c{compartment}{opal}"
            cleaned = "".join(e for e in merged if e.isalnum())
            return cleaned.lower()

        return filtered_mergeconfig.apply(
            lambda row: merge_and_clean(row["compartment"], row["opal"]), axis=1
        ).tolist()

    @property
    def _filtered_mergeconfig(self) -> DataFrame:
        return self.mergeconfig[
            (
                self.mergeconfig[APDBTCONST.BATCHID]
                == self.mergeconfig[APDBTCONST.BATCHID].min()
            )
            & (self.mergeconfig["opal"] != "AF")
            & (self.mergeconfig["opal"] != "DAPI")
        ].copy()

    def get_phenotype(self, ptype: Union[int, Iterable]) -> Union[str, list]:
        """
        Select the phenotype string from ptype.

        Args:
            ptype: A ptype or list of ptypes.
        """
        if isinstance(ptype, str):
            raise TypeError(
                " ".join(
                    (
                        f"ptype should be int or iterable not {type(ptype)}",
                        "you may need ``get_ptype``",
                    )
                )
            )
        if isinstance(ptype, int):
            return (
                self.phenotype.set_index(APDBTCONST.PTYPE).loc[ptype].phenotype
            )
        ptype = list(ptype)
        return (
            self.phenotype.set_index(APDBTCONST.PTYPE)
            .loc[ptype]
            .phenotype.tolist()
        )

    def get_ptype(self, phenotype: Union[str, Iterable]) -> Union[int, list]:
        """
        Select the ptype number from phenotype input.

        Args:
            phenotype: A phenotype or list of phenotypes
        """
        if isinstance(phenotype, int):
            raise TypeError(
                " ".join(
                    (
                        "phenotype should be str or iterable not",
                        f"{type(phenotype)} you may need ``get_phenotype``",
                    )
                )
            )
        if not isinstance(phenotype, str) and isinstance(phenotype, Iterable):
            phenotype = list(phenotype)
        return (
            self.phenotype.set_index(APDBTCONST.PHENOTYPE)
            .loc[phenotype]
            .ptype.tolist()
        )


class Cells(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with cell level information,
    allowing reference to them as class properties.
    """

    mirror_name = "Cells"
    mirrored_tables = (
        "cellall",
        "celltag",
        "randomcell",
        "neighbors",
        "neighborsdr",
        "neighborsrr",
    )


class Controls(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the controls stained
    with slides, allowing reference to them as class properties.
    """

    mirror_name = "Controls"
    mirrored_tables = (
        "ctrlcores",
        "ctrlfluxes",
        "ctrlsamples",
    )


class Corrections(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the image corrections
    applied to the images, allowing reference to them as class properties.
    """

    mirror_name = "Corrections"
    mirrored_tables = (
        "affine",
        "align",
        "calibrations",
    )


class Geom(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with cell and annotation geometries,
    allowing reference to them as class properties.
    """

    mirror_name = "Geoms"
    mirrored_tables = (
        "annotations",
        "cellgeom",
        "cellpos",
        "cellposwithgtdist",
        "fieldgeometry",
        "rtanno_b",
    )


class Grids(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the image grids
    and the zindex lookups, allowing reference to them as class properties.
    """

    mirror_name = "Grids"
    mirrored_tables = (
        "cellposzindex",
        "cellzindex",
        "gridarea",
        "griddefinition",
        "gridgeometry",
        "zindexlookup",
    )


class HPFs(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information related to
    the high powered fields imaged for the whole slide images,
    allowing reference to them as class properties.
    """

    mirror_name = "HPFs"
    mirrored_tables = (
        "exposures",
        "hpf",
        "hpfall",
    )


class Images(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with image information, allowing reference
    to them as class properties.
    """

    mirror_name = "Images"
    mirrored_tables = (
        "qptiff",
        "zoomc",
    )


class LoadFiles(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the file loading
    on database creation, allowing reference to them as class properties.
    """

    mirror_name = "LoadFiles"
    mirrored_tables = (
        "imstat",
        "loadfiles",
        "loadfilesp",
    )


class MetaData(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with metadata information,
    allowing reference to them as class properties.
    """

    mirror_name = "MetaData"
    mirrored_tables = (
        "clinical",
        "cohort",
        "constants",
        "extendedclinical",
        "samples",
        "slides",
    )


class Overlaps(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the overlaping
    regions between high powered fields, allowing reference to them
    as class properties.
    """

    mirror_name = "Overlaps"
    mirrored_tables = (
        "duplicates",
        "overlapgeometry",
        "overlaplayers",
        "overlaps",
        "fieldoverlaps",
    )
