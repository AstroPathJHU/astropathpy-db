"""
Basic database utilities for setting a wsi access point
"""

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
