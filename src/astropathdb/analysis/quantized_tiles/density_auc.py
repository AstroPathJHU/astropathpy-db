"""
basic class for graphing and visualizing things
"""

from typing import Optional, Union

import pandas
from scipy.stats import mannwhitneyu, ranksums


class HotSpotAUC:
    """
    class for computing the AUC Heatmap

    Args:
    """

    def __init__(
        self,
        hotspot_data: pandas.DataFrame,
        groups_df: pandas.DataFrame,
        negative_correlations: Optional[Union[str, list]] = "axis_defaults",
        expression_marker: Optional[str] = "pd1",
        metric: Optional[str] = "AUC",
        group_filters: Optional[str] = "axis_defaults",
    ):
        #
        hotspot_data = hotspot_data.copy()
        self.__handle_default_negative_correlations(negative_correlations)
        self.__handle_default_group_filters(group_filters, expression_marker)
        self.__metric = metric.lower()
        self.__groups_df = groups_df
        hotspot_data = self.__parse_columns(hotspot_data, expression_marker)
        self.auc_data = self.__compute_hotspot_auc(hotspot_data)

    @staticmethod
    def __handle_default_mappings(variable, default_mapping):
        #
        if variable is not None and isinstance(variable, str):
            if variable == "axis_defaults":
                return default_mapping
            return [variable]
        return variable

    def __handle_default_negative_correlations(self, negative_correlations):
        self.__negative_correlations = self.__handle_default_mappings(
            negative_correlations,
            ["Tumor;all", "CD163;all", "CD163;PDL1-", "Tumor;PDL1-"],
        )

    def __handle_default_group_filters(
        self, group_filters, expression_marker
    ) -> None:
        if (
            isinstance(expression_marker, str)
            and expression_marker.lower() == "pd1"
        ):
            self.__group_filters = self.__handle_default_mappings(
                group_filters, ["quantile", "CD163", "Tumor"]
            )
        elif (
            isinstance(expression_marker, str)
            and expression_marker.lower() == "pdl1"
        ):
            self.__group_filters = self.__handle_default_mappings(
                group_filters, ["quantile", "Other"]
            )
        else:
            self.__group_filters = self.__handle_default_mappings(
                group_filters, []
            )

    def __parse_columns(self, hotspot_data, expression_marker):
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
            hotspot_data[
                [f"mytype_{specifier[0]}", f"mytype_{specifier[1]}"]
            ] = hotspot_data["mytype"].str.split("-TO-", expand=True)
            #
            hotspot_data[[f"{column}_{specifier[0]}" for column in columns]] = (
                hotspot_data[f"mytype_{specifier[0]}"].str.split(
                    ";", expand=True
                )
            )
            hotspot_data[[f"{column}_{specifier[1]}" for column in columns]] = (
                hotspot_data[f"mytype_{specifier[1]}"].str.split(
                    ";", expand=True
                )
            )
            #
            self.__x = "distance"
            #
        else:
            self.__comparison_type = {expression_marker.upper(): "all"}
            hotspot_data[
                ["phenotype_all", "expression_all", "quantile_all"]
            ] = hotspot_data["mytype"].str.split(";", expand=True)
            self.__x = "mrank"
        #
        return hotspot_data

    def __filter_hotspot_data(self, hotspot_data):
        """
        Filter hotspot output data on the expression marker and group_filters.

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
                filtered_hotspot_data[f"expression_{key}"].str.contains(
                    expression
                )
            ]
        #
        # apply group filters, with the global_positive string first
        #
        if "quantile" in self.__group_filters:
            for expression, key in self.__comparison_type.items():
                filtered_hotspot_data = filtered_hotspot_data.drop(
                    filtered_hotspot_data[
                        (
                            filtered_hotspot_data[
                                f"expression_{key}"
                            ].str.contains(r".*\+", regex=True)
                        )
                        & (filtered_hotspot_data[f"quantile_{key}"].isnull())
                    ].index
                )
            self.__group_filters.remove("quantile")
        #
        if "binary" in self.__group_filters:
            for expression, key in self.__comparison_type.items():
                filtered_hotspot_data = filtered_hotspot_data.drop(
                    filtered_hotspot_data[
                        (filtered_hotspot_data[f"quantile_{key}"].notnull())
                    ].index
                )
            self.__group_filters.remove("binary")
        #
        if self.__group_filters is not None and len(self.__group_filters) > 0:
            for expression, key in self.__comparison_type.items():
                filtered_hotspot_data = filtered_hotspot_data.drop(
                    filtered_hotspot_data[
                        filtered_hotspot_data[f"phenotype_{key}"].isin(
                            self.__group_filters
                        )
                    ].index
                )
        #
        return filtered_hotspot_data

    def __compute_auc(self, filtered_hotspot_data):  # , 'all;PDL1-')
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
        auc_data_formatted = auc_data.apply(pandas.Series).reset_index()
        return auc_data_formatted

    def __pivot_auc_data(self, auc_data_formatted):
        #
        return auc_data_formatted.pivot(
            index="mytype", columns=self.__x, values=self.__metric
        )

    def __sort_auc_pivot_data(self, auc_pivot_data):
        if "quantile" not in self.__group_filters:
            return auc_pivot_data
        sorting_frame = (
            auc_pivot_data.index.str.split(";", expand=True)
            .to_frame()[2]
            .str.split(":", expand=True)[1]
            .str.split("of", expand=True)[0]
        )
        sorted_ind = (
            sorting_frame.reset_index()
            .sort_values(by=["level_0", 0], ascending=[True, False])
            .index
        )
        return auc_pivot_data.iloc[sorted_ind]

    def __compute_hotspot_auc(self, hotspot_data):
        #
        filtered_hotspot_data = self.__filter_hotspot_data(hotspot_data)
        #
        auc_data_formatted = self.__compute_auc(filtered_hotspot_data)
        #
        auc_pivot_data = self.__pivot_auc_data(auc_data_formatted)
        #
        return self.__sort_auc_pivot_data(auc_pivot_data)


def estimate_auc(this_group, ranksum=False):
    """
    estimate AUC of data groups
    """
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
    output = {"p": p, "u": u, "auc": auc, "n1": n1, "n2": n2}
    #
    return output


def estimate_density_table_auc(
    hotspot_data: pandas.DataFrame,
    groups_df: pandas.DataFrame,
    negative_correlations: Optional[Union[str, list]] = "axis_defaults",
    expression_marker: Optional[str] = "pd1",
    metric: Optional[str] = "AUC",
    group_filters: Optional[str] = "axis_defaults",
):
    """
    Estimate the AUC for parameters in a density table.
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
