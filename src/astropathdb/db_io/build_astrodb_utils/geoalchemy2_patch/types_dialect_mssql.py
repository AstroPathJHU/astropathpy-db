# pylint: skip-file

"""This module defines specific functions for MSSQL dialect."""
from geoalchemy2.elements import RasterElement  # noqa
from geoalchemy2.elements import WKBElement  # noqa
from geoalchemy2.elements import WKTElement  # noqa
from geoalchemy2.shape import to_shape  # noqa


def bind_processor_process(spatial_type, bindvalue):
    return bindvalue
