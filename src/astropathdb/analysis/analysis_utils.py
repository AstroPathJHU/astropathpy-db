"""base class for analysis"""

import functools

from spatialdata import SpatialData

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


class AnalysisBase:
    """base class for tools

    Args:
        spatial: The spatial data object
        kwargs: Filters for datatype in the for of the SQL filters
    """

    def __init__(
        self,
        sdata: SpatialData = None,
        astrodb: AstroDB = None,
        table_name=None,
        **data_filters,
    ):
        #
        self.output_data = None
        self.sdata = sdata
        self.astrodb = astrodb
        #
        if astrodb is not None:
            self._data_filters = self.astrodb.update_filter_dict(
                **dict(data_filters)
            )
        else:
            self._data_filters = dict(data_filters)
            if table_name is None or sdata is None:
                raise ValueError(
                    "Must pass both a table_name & spatialdata or astrodb"
                )
        #
        self._table_name = table_name

    def _validate_opal_input(self, opal, table_name="celltag", cols=None):
        #
        opal = str(opal)
        #
        if table_name == "celltag" and cols is None:
            cols = self.astrodb.cellmeta.expression_columns
        if cols is None:
            return opal
        #
        if opal not in cols:
            opal = [col for col in cols if opal == col[-len(opal) :]]
            if len(opal) != 1:
                raise ValueError(f"opal input {opal} is not valid")
            opal = opal[0]
        return opal

    def _filter_sdata(self, adata):
        for n, f in self._data_filters.items():
            #
            if n not in adata.obs.columns:
                raise ValueError(f"{n} filter not valid")
                # add all checks on filters
            filter_value = f.get("val", f.get(n, None))
            if filter_value is None:
                raise ValueError(f"{n} filter is not valid")
            adata = adata[adata.obs[n] == filter_value]
        #
        return adata
