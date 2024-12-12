"""base class for analysis"""

import functools

from ..db_io.build_astrodb import AstroDB


def alias(aliases):
    """from https://stackoverflow.com/a/29374525"""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(**kwargs):
            for name, alia in aliases.items():
                if name not in kwargs and alia in kwargs:
                    kwargs[name] = kwargs[alia]
            return func(**kwargs)

        return wrapper

    return decorator


class DatabaseAnalysisBase:
    """base class for tools

    Args:
        spatial: The spatial data object
        kwargs: Filters for datatype in the for of the SQL filters
    """

    def __init__(self, astrodb: AstroDB = None, **data_filters):
        #
        self.output_data = None
        self.astrodb = astrodb
        self._data_filters = dict(data_filters)
        #
        if self._data_filters.get("ptype"):
            self._data_filters["ptype"] = self.astrodb.update_ptype_filter(
                self._data_filters.get("ptype")
            )
