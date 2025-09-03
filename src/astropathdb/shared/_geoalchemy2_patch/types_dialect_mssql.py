# pylint: skip-file

"""This module defines specific functions for MSSQL dialect."""

from geoalchemy2.elements import RasterElement  # noqa
from geoalchemy2.elements import WKBElement
from geoalchemy2.elements import WKTElement
from geoalchemy2.shape import to_shape


def bind_processor_process(spatial_type, bindvalue):

    if isinstance(bindvalue, str) and bindvalue[:2] == "0x":
        # If the bindvalue is a hex string, we assume it is WKB
        bindvalue = WKBElement(bytes.fromhex(bindvalue[2:]))

    if isinstance(bindvalue, WKTElement):
        bindvalue = bindvalue.as_wkt()
        if bindvalue.srid <= 0:
            bindvalue.srid = spatial_type.srid
        return bindvalue
    elif isinstance(bindvalue, WKBElement):
        if "wkb" not in spatial_type.from_text.lower():
            return to_shape(bindvalue).wkt
        return bindvalue.data
    return bindvalue
