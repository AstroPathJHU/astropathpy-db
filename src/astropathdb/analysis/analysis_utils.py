"""base class for analysis."""

import functools
from collections.abc import Callable
from typing import Any

from anndata import AnnData
from spatialdata import SpatialData

from astropathdb.db_io.build_astrodb import AstroDB


def alias(aliases: dict[str, str]) -> Callable[[Callable], Callable]:
    """From https://stackoverflow.com/a/29374525."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(**kwargs) -> Any:
            for name, alia in aliases.items():
                if name not in kwargs and alia in kwargs:
                    kwargs[name] = kwargs[alia]
            return func(**kwargs)

        return wrapper

    return decorator


class AnalysisBase:
    """base class for tools.

    Args:
        spatial: The spatial data object
        kwargs: Filters for datatype in the for of the SQL filters
    """

    def __init__(
        self,
        sdata: SpatialData | None = None,
        astrodb: AstroDB | None = None,
        table_name: str | None = None,
        **data_filters,
    ) -> None:
        #
        self.output_data = None
        self.sdata = sdata
        self.astrodb = astrodb
        #
        if astrodb is not None:
            self._data_filters = self.astrodb.update_filter_dict(**dict(data_filters))
        else:
            self._data_filters = dict(data_filters)
            if table_name is None or sdata is None:
                msg = "Must pass both a table_name & spatialdata or astrodb"
                raise ValueError(msg)
        #
        self._table_name = table_name

    def _validate_opal_input(
        self, opal: str, table_name: str | None = "celltag", cols: list[str] | None = None
    ) -> str:
        #
        opal = str(opal)
        #
        if table_name == "celltag" and cols is None:
            cols = self.astrodb.cellmeta.expression_columns
        if cols is None:
            return opal
        #
        if opal not in cols:
            matches = [col for col in cols if opal == col[-len(opal) :]]
            if len(matches) != 1:
                msg = f"opal input {opal} is not valid"
                raise ValueError(msg)
            opal = matches[0]
        return opal

    def _filter_sdata(self, adata: AnnData) -> AnnData:
        for n, f in self._data_filters.items():
            #
            if n not in adata.obs.columns:
                msg = f"{n} filter not valid"
                raise ValueError(msg)
                # add all checks on filters
            filter_value = f.get("val", f.get(n, None))
            if filter_value is None:
                msg = f"{n} filter is not valid"
                raise ValueError(msg)
            adata = adata[adata.obs[n] == filter_value]
        #
        return adata

    def _qualified_filters(self, table_name: str) -> dict[str, dict[str, Any]]:
        """The data filters with each column named through ``table_name``.

        A filter that names its own ``table_name`` keeps it.
        """
        filters = {}
        for name, value in self._data_filters.items():
            mapping = value if isinstance(value, dict) else {"val": value}
            filters[name] = {"table_name": table_name, **mapping}
        return filters
