# pylint: skip-file
"""This module defines specific functions for MSSQL dialect."""

from sqlalchemy import text  # noqa
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.mssql.base import ischema_names as _mssql_ischema_names
from sqlalchemy.sql.sqltypes import NullType  # noqa

from geoalchemy2 import functions
from geoalchemy2.admin.dialects.common import _check_spatial_type
from geoalchemy2.admin.dialects.common import _spatial_idx_name
from geoalchemy2.admin.dialects.common import setup_create_drop
from geoalchemy2.admin.dialects.common import compile_bin_literal
from geoalchemy2.types import Geography  # noqa
from geoalchemy2.types import Geometry
from geoalchemy2.functions import GenericFunction  # noqa

_POSSIBLE_TYPES = [
    "geometry",
    "point",
    "linestring",
    "polygon",
    "multipoint",
    "multilinestring",
    "multipolygon",
    "geometrycollection",
]
for _type in _POSSIBLE_TYPES:
    _mssql_ischema_names[_type] = Geometry


def reflect_geometry_column(inspector, table, column_info) -> None:
    """geoalchemy2 uses this to get attributes of the column on reflection.

    primarily used to get SRID, new dimensions, specific geometry type, and
    spatial index. i don't know if we need to do anything here unless we
    start using the SRID, dimensions, or spatial indexing.
    """
    if not isinstance(column_info.get("type"), Geometry):
        column_info["type"]._spatial_index_reflected = False
        return
    return


def before_create(table, bind, **kw) -> None:

    dialect, _gis_cols, _regular_cols = setup_create_drop(table, bind)
    current_indexes = set(table.indexes)
    for idx in current_indexes:
        for col in table.info["_saved_columns"]:
            if (
                _check_spatial_type(col.type, Geometry, dialect)
            ) and col in idx.columns.values():
                table.indexes.remove(idx)
                if idx.name != _spatial_idx_name(table.name, col.name) or not getattr(
                    col.type, "spatial_index", False
                ):
                    table.info["_after_create_indexes"].append(idx)

    table.columns = table.info.pop("_saved_columns")


def after_create(table, bind, **kw) -> None:
    # dialect = bind.dialect

    # table.columns = table.info.pop("_saved_columns")

    # for col in table.columns:
    #    # Add spatial indices for the Geometry and Geography columns
    #     if (
    #        _check_spatial_type(col.type, (Geometry, Geography), dialect)
    #         and col.type.spatial_index is True
    #         and col.computed is None
    #    ):
    #       # If the index does not exist, define it and create it
    #       if not [i for i in table.indexes if col in i.columns.values()]:
    #           sql = "ALTER TABLE {} ADD SPATIAL INDEX({});".format(
    #               table.name, col.name
    #           )
    #           q = text(sql)
    #            bind.execute(q)

    # for idx in table.info.pop("_after_create_indexes"):
    #    table.indexes.add(idx)
    return


def before_drop(table, bind, **kw) -> None:
    return


def after_drop(table, bind, **kw) -> None:
    return


#
# edit by Benjamin Green - 02.04.2024
# provide the name changes for mssql
# all functions typed as geometry will be
# designated [columnname].STFUNC()
#
_MSSQL_FUNCTIONS = {
    "ST_Area": ["STArea", Geometry],
    "ST_AsBinary": ["STAsBinary", Geometry],
    "ST_AsEWKB": ["STAsBinary", Geometry],
    "ST_AsText": ["STAsText", Geometry],
    "ST_Boundary": ["STBoundary", Geometry],
    "ST_Buffer": ["STBuffer", Geometry],
    "ST_Centroid": ["STCentroid", Geometry],
    "ST_Contains": ["STContains", Geometry],
    "ST_ConvexHull": ["STConvexHull", Geometry],
    "ST_Crosses": ["STCrosses", Geometry],
    # '': ['STCurveN', Geometry],
    "ST_CurveToLine": ["STCurveToLine", Geometry],
    "ST_Difference": ["STDifference", Geometry],
    "ST_Dimension": ["STDimension", Geometry],
    "ST_Disjoint": ["STDisjoint", Geometry],
    "ST_Distance": ["STDistance", Geometry],
    "ST_EndPoint": ["STEndpoint", Geometry],
    "ST_Envelope": ["STEnvelop", Geometry],
    "ST_Equals": ["STEquals", Geometry],
    "ST_ExteriorRing": ["STExteriorRing", Geometry],
    "ST_GeometryN": ["STGeometryN", Geometry],
    "ST_GeometryType": ["STGeometryType", Geometry],
    "ST_InteriorRingN": ["STInteriorRingN", Geometry],
    "ST_Intersection": ["STIntersection", Geometry],
    "ST_Intersects": ["STIntersects", Geometry],
    "ST_IsClosed": ["STIsClosed", Geometry],
    "ST_IsEmpty": ["STIsEmpty", Geometry],
    "ST_IsRing": ["STIsRing", Geometry],
    "ST_IsSimple": ["STIsSimple", Geometry],
    "ST_IsValid": ["STIsValid", Geometry],
    "ST_Length": ["STLength", Geometry],
    # '': ['STNumCurves', Geometry],
    "ST_NumGeometries": ["STNumGeometries", Geometry],
    "ST_NumInteriorRing": ["STNumInteriorRing", Geometry],
    "ST_NumPoints": ["STNumPoints", Geometry],
    "ST_Overlaps": ["STOverlaps", Geometry],
    "ST_PointN": ["STPointN", Geometry],
    "ST_PointOnSurface": ["STPointOnSurface", Geometry],
    "ST_Relate": ["STRelate", Geometry],
    "ST_SRID": ["STSrid", Geometry],
    "ST_StartPoint": ["STStartPoint", Geometry],
    "ST_SymDifference": ["STSymDifference", Geometry],
    "ST_Touches": ["STTouches", Geometry],
    "ST_Union": ["STUnion", Geometry],
    "ST_Within": ["STWithin", Geometry],
    "ST_X": ["STX", Geometry],
    "ST_Y": ["STY", Geometry],
    "ST_IsValidDetail": ["IsValidDetail", Geometry],
    "ST_M": ["M", Geometry],
    "ST_MakeValid": ["MakeValid", Geometry],
    "ST_ShortestLine": ["ShortestLineTo", Geometry],
    # '': ['BufferWithCurves', Geometry],
    # '': ['BufferWithTolerance', Geometry],
    # '': ['CurveToLineWithTolerance', Geometry],
    # '': ['Filter', Geometry],
    # '': ['HasM', Geometry],
    # '': ['HasZ', Geometry],
    # '': ['InstanceOf', Geometry],
    # '': ['IsNull', Geometry],
    # '': ['Reduce', Geometry],
    # '': ['MinDbCompatabilityLevel', Geometry],
    # '': ['ToString', Geometry],
    # '': ['Z', Geometry],
    "ST_GeomFromEWKT": "STGeomFromText",
    "ST_GeomFromText": "STGeomFromText",
    "ST_GeomFromEWKB": "STGeomFromWKB",
    "ST_GeomFromWKB": "STGeomFromWKB",
    # "ST_AsGeoJSON": ""
    # TODO: should add the OGC Static Geometry Methods
    # TODO: should empty methods not available in MSSQL
}


def _compiles_mssql(cls, fn) -> None:
    #
    # edit by Benjamin Green - 02.04.2024
    # allows for changing the type of the function
    # not just the function name, so that we can implement
    # more of the geometry functions in MSSQL
    #
    if isinstance(fn, list):
        #
        def _compile_mssql(element, compiler, **kw):
            #
            processed_args = compiler.process(element.clauses, **kw)
            processed_args = processed_args.split(",")
            #
            if len(processed_args) > 1:
                return f"{processed_args[0]}.{fn[0]} ({processed_args[1]})"
            else:
                return "{}.{}()".format(processed_args[0], fn[0])

    else:
        #
        def _compile_mssql(element, compiler, **kw):
            return "{}({})".format(fn, compiler.process(element.clauses, **kw))

    #
    compiles(getattr(functions, cls), "mssql")(_compile_mssql)


def register_mssql_mapping(mapping) -> None:
    """Register compilation mappings for the given functions.

    Args:
        mapping: Should have the following form::

                {
                    "function_name_1": "mssql_function_name_1",
                    "function_name_2": "mssql_function_name_2",
                    ...
                }
    """
    for cls, fn in mapping.items():
        _compiles_mssql(cls, fn)


register_mssql_mapping(_MSSQL_FUNCTIONS)


def _compile_GeomFromText_MSSql(element, compiler, **kw):
    identifier = "geometry::STGeomFromText"
    compiled = compiler.process(element.clauses, **kw)
    srid = element.type.srid

    if srid > 0:
        return "{}({}, {})".format(identifier, compiled, srid)
    else:
        return "{}({}, 0)".format(identifier, compiled)


def _compile_GeomFromWKB_MSSql(element, compiler, **kw):
    #
    identifier = "geometry::STGeomFromWKB"
    #
    clauses = list(element.clauses)
    #
    try:
        srid = clauses[1].value
    except (IndexError, TypeError, ValueError):
        srid = element.type.srid

    if kw.get("literal_binds", False):
        wkb_clause = compile_bin_literal(clauses[0])
        prefix = "0x"
        suffix = ""
    else:
        wkb_clause = clauses[0]
        prefix = ""
        suffix = ""
    #
    compiled = compiler.process(wkb_clause, **kw)
    #
    if srid > 0:
        return "{}({}{}{}, {})".format(identifier, prefix, compiled, suffix, srid)
    else:
        return "{}({}{}{}, 0)".format(identifier, prefix, compiled, suffix)


@compiles(functions.ST_GeomFromText, "mssql")  # type: ignore
def _MSSQL_ST_GeomFromText(element, compiler, **kw):
    return _compile_GeomFromText_MSSql(element, compiler, **kw)


@compiles(functions.ST_GeomFromEWKT, "mssql")  # type: ignore
def _MSSQL_ST_GeomFromEWKT(element, compiler, **kw):
    return _compile_GeomFromText_MSSql(element, compiler, **kw)


@compiles(functions.ST_GeomFromWKB, "mssql")  # type: ignore
def _MSSQL_ST_GeomFromWKB(element, compiler, **kw):
    return _compile_GeomFromWKB_MSSql(element, compiler, **kw)


@compiles(functions.ST_GeomFromEWKB, "mssql")  # type: ignore
def _MSSQL_ST_GeomFromEWKB(element, compiler, **kw):
    return _compile_GeomFromWKB_MSSql(element, compiler, **kw)
