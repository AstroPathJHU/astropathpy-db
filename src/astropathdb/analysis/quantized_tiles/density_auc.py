"""basic class for graphing and visualizing things."""

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, ranksums


class HotSpotAUC:
    """class for computing the AUC Heatmap.

    Args:
        hotspot_data: A DataFrame containing the hotspot data.
        groups_df: A DataFrame containing the group information.
        negative_correlations: A list of negative correlations to consider.
        expression_marker: The expression marker to use.
        metric: The metric to use.
        group_filters: A list of group filters to apply.
    """

    def __init__(
        self,
        hotspot_data: pd.DataFrame,
        groups_df: pd.DataFrame,
        negative_correlations: str | list[str] = "axis_defaults",
        expression_marker: str = "pd1",
        metric: str = "AUC",
        group_filters: str | list[str] = "axis_defaults",
    ) -> None:
        #
        hotspot_data = hotspot_data.copy()
        self.__handle_default_negative_correlations(negative_correlations)
        self.__handle_default_group_filters(group_filters, expression_marker)
        self.__metric = metric.lower()
        self.__groups_df = groups_df
        hotspot_data = self.__parse_columns(hotspot_data, expression_marker)
        self.auc_data = self.__compute_hotspot_auc(hotspot_data)

    @staticmethod
    def __handle_default_mappings(
        variable: str | list[str], default_mapping: list[str]
    ) -> list[str]:
        #
        if isinstance(variable, str) and variable == "axis_defaults":
            return default_mapping
        return variable if isinstance(variable, list) else [variable]

    def __handle_default_negative_correlations(
        self, negative_correlations: str | list[str]
    ) -> None:
        self.__negative_correlations = self.__handle_default_mappings(
            negative_correlations,
            ["Tumor;all", "CD163;all", "CD163;PDL1-", "Tumor;PDL1-"],
        )

    def __handle_default_group_filters(
        self, group_filters: str | list[str], expression_marker: str
    ) -> None:
        if isinstance(expression_marker, str) and expression_marker.lower() == "pd1":
            self.__group_filters = self.__handle_default_mappings(
                group_filters, ["quantile", "CD163", "Tumor"]
            )
        elif isinstance(expression_marker, str) and expression_marker.lower() == "pdl1":
            self.__group_filters = self.__handle_default_mappings(
                group_filters, ["quantile", "Other"]
            )
        else:
            self.__group_filters = self.__handle_default_mappings(group_filters, [])

    @staticmethod
    def __split_mytype(mytype: pd.Series) -> pd.DataFrame:
        """Split ``mytype`` into phenotype, expression, and quantile, null where absent."""
        return mytype.str.split(";", expand=True).reindex(columns=range(3))

    def __parse_columns(
        self, hotspot_data: pd.DataFrame, expression_marker: str
    ) -> pd.DataFrame:
        #
        columns = [
            "phenotype",
            "expression",
            "quantile",
        ]
        #
        if any(hotspot_data["mytype"].str.contains("-TO-")):
            #
            specifier = ["left", "right"]
            #
            self.__comparison_type = {
                expression_marker[0].upper(): specifier[0],
                expression_marker[1].upper(): specifier[1],
            }
            #
            hotspot_data[[f"mytype_{specifier[0]}", f"mytype_{specifier[1]}"]] = hotspot_data[
                "mytype"
            ].str.split("-TO-", expand=True)
            #
            for side in specifier:
                hotspot_data[[f"{column}_{side}" for column in columns]] = self.__split_mytype(
                    hotspot_data[f"mytype_{side}"]
                )
            #
            self.__x = "distance"
            #
        else:
            self.__comparison_type = {expression_marker.upper(): "all"}
            hotspot_data[[f"{column}_all" for column in columns]] = self.__split_mytype(
                hotspot_data["mytype"]
            )
            self.__x = "mrank"
        #
        return hotspot_data

    def __filter_hotspot_data(self, hotspot_data: pd.DataFrame) -> pd.DataFrame:
        """Filter hotspot output data on the expression marker and group_filters.

        Valid group filters are:
            - quantile: Remove the data without a tertile
              specification (always keep negatives)
            - binary: Remove the data with quantile expressions
            - list of phenotypes to exclude, will be passed to an ``isin``
              regex search of 'mytype' with an ``|`` separator.
        """
        #
        # expression marker filter
        #
        filtered_hotspot_data = hotspot_data.copy()
        #
        for expression, key in self.__comparison_type.items():
            filtered_hotspot_data = filtered_hotspot_data[
                filtered_hotspot_data[f"expression_{key}"].isin(
                    (
                        f"{expression}+",
                        f"{expression}-",
                    )
                )
            ]
        #
        # apply group filters, with the global_positive string first
        #
        filters = []
        #
        if "quantile" in self.__group_filters:
            filters = [
                ~(
                    (
                        filtered_hotspot_data[f"expression_{key}"].str.contains(
                            r".*\+", regex=True
                        )
                    )
                    & (filtered_hotspot_data[f"quantile_{key}"].isnull())
                )
                for key in self.__comparison_type.values()
            ]
        #
        if "binary" in self.__group_filters:
            filters.extend(
                [
                    filtered_hotspot_data[f"quantile_{key}"].isnull()
                    for key in self.__comparison_type.values()
                ]
            )
        #
        if self.__group_filters is not None and len(self.__group_filters) > 0:
            filters.extend(
                [
                    ~filtered_hotspot_data[f"phenotype_{key}"].isin(self.__group_filters)
                    for key in self.__comparison_type.values()
                ]
            )
        #
        if not filters:
            return filtered_hotspot_data
        filters = np.logical_and.reduce(filters)
        return filtered_hotspot_data.loc[filters]

    def __compute_auc(self, filtered_hotspot_data: pd.DataFrame) -> pd.DataFrame:
        """Estimate AUC of filtered hotspot data.

        may need to add 'all;PDL1-' to the group filters.
        """
        # add grouping variable
        hdata_with_groups = (
            filtered_hotspot_data.set_index("sampleid")
            .join(self.__groups_df.set_index("sampleid"), how="right")
            .reset_index()
        )
        # set directions
        hdata_with_groups["alternative"] = "greater"
        hdata_with_groups.loc[
            hdata_with_groups["mytype"].isin(self.__negative_correlations),
            "alternative",
        ] = "less"
        # set groups and get auc
        auc_data = hdata_with_groups.groupby([self.__x, "run", "mytype"]).apply(
            estimate_auc, include_groups=False
        )
        # format and sort
        return auc_data.apply(pd.Series).reset_index()

    def __pivot_auc_data(self, auc_data_formatted: pd.DataFrame) -> pd.DataFrame:
        #
        return auc_data_formatted.pivot(index="mytype", columns=self.__x, values=self.__metric)

    def __sort_auc_pivot_data(self, auc_pivot_data: pd.DataFrame) -> pd.DataFrame:
        if "quantile" not in self.__group_filters:
            return auc_pivot_data
        sorting_frame = pd.DataFrame(
            {
                "phenotype": auc_pivot_data.index.str.split(";").str[0],
                "quantile": auc_pivot_data.index.str.extract(r":(\d+)of", expand=False),
            }
        ).astype({"quantile": float})
        sorted_ind = sorting_frame.sort_values(
            by=["phenotype", "quantile"], ascending=[True, False]
        ).index
        return auc_pivot_data.iloc[sorted_ind]

    def __compute_hotspot_auc(self, hotspot_data: pd.DataFrame) -> pd.DataFrame:
        #
        filtered_hotspot_data = self.__filter_hotspot_data(hotspot_data)
        #
        auc_data_formatted = self.__compute_auc(filtered_hotspot_data)
        #
        auc_pivot_data = self.__pivot_auc_data(auc_data_formatted)
        #
        return self.__sort_auc_pivot_data(auc_pivot_data)


def estimate_auc(this_group: pd.DataFrame, *, ranksum: bool = False) -> dict:
    """Estimate AUC of data groups."""
    #
    alternative = this_group.loc[:, "alternative"].iloc[0]
    #
    x = this_group.loc[this_group["groups"] == 1, "dens"]
    y = this_group.loc[this_group["groups"] == 0, "dens"]
    #
    n1 = len(x)
    n2 = len(y)
    #
    if ranksum:
        stat, p = ranksums(x, y, alternative=alternative)
        u = stat - ((n1 * (n1 + 1)) / 2)
    else:
        u, p = mannwhitneyu(x, y, alternative=alternative)
    #
    auc = u / (n1 * n2)
    #
    if alternative == "less":
        auc = 1 - auc
    #
    return {"p": p, "u": u, "auc": auc, "n1": n1, "n2": n2}


def estimate_density_table_auc(
    hotspot_data: pd.DataFrame,
    groups_df: pd.DataFrame,
    negative_correlations: str | list[str] = "axis_defaults",
    expression_marker: str = "pd1",
    metric: str = "AUC",
    group_filters: str | list[str] = "axis_defaults",
) -> pd.DataFrame:
    """Estimate how well each density in a density table separates two sample groups.

    Each ``mytype`` of ``expression_marker`` is scored at every ``mrank`` by comparing its
    densities between the samples of group 1 and those of group 0.

    Args:
        hotspot_data: Density table with the columns ``sampleid``, ``mytype``, ``dens``,
            ``mrank``, and ``run``. A ``mytype`` reads ``Phenotype;MARKER-``,
            ``Phenotype;MARKER+``, or ``Phenotype;MARKER+;MARKER:1of3``.
        groups_df: One row per sample with the columns ``sampleid`` and ``groups``, where
            ``groups`` is 1 or 0.
        negative_correlations: Each ``mytype`` expected to be denser in group 0, scored in
            that direction. ``"axis_defaults"`` selects the tumor and CD163 totals and their
            PDL1 negative populations.
        expression_marker: Expression marker whose ``mytype`` rows are scored, in any
            letter case, such as ``"pd1"``, ``"pdl1"``, or ``"lag3"``.
        metric: Statistic to return; ``"AUC"``, ``"p"``, or ``"u"``.
        group_filters: Rows to leave out. ``"quantile"`` drops marker positive rows that
            have no quantile, ``"binary"`` drops rows that have one, and any other entry
            names a phenotype to drop. ``"axis_defaults"`` selects a preset for ``"pd1"``
            and ``"pdl1"`` and no filter for any other marker.

    Returns:
        The statistic with one row per ``mytype`` and one column per ``mrank``. Under the
        ``"quantile"`` filter, each phenotype's rows run from its highest quantile down to
        its marker negative row.

    Examples:
        .. code-block:: python

            auc = estimate_density_table_auc(
                hotspot_data,
                groups_df,
                expression_marker="lag3",
                group_filters=["quantile"],
            )
    """
    auc_class = HotSpotAUC(
        hotspot_data=hotspot_data,
        groups_df=groups_df,
        negative_correlations=negative_correlations,
        expression_marker=expression_marker,
        metric=metric,
        group_filters=group_filters,
    )
    return auc_class.auc_data
