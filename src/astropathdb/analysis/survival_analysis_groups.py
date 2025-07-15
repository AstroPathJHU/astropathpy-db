"""
Class for grouping patients to then perform surival
analysis on
"""

from typing import Optional, Dict, List, Union
import pandas as pd
import numpy as np

from ..shared._constants import ANALYSISREF


class SurvivalAnalysisGroups:
    """
    Class for grouping patients to then perform surival
    analysis on
    """

    def __init__(
        self,
        patient_data: pd.DataFrame,
        feature_groups: Dict[int, List[str]],
        cutoffs: List[Union[int, float]],
        pre_grouping_variable: Optional[str] = None,
    ):
        self.patient_data = patient_data
        self.feature_groups = feature_groups
        self.cutoffs = cutoffs
        self.pre_grouping_variable = pre_grouping_variable

        self._sanity_check()
        self.pre_grouped_patients = self._pre_group()

        num_patients = patient_data.shape[0]
        cutoff_type = type(self.cutoffs[0])
        self.fractional_cutoffs = cutoff_type == float
        self.create_remaining_group = (
            sum(cutoffs) < 1
            if self.fractional_cutoffs
            else sum(cutoffs) < num_patients
        )

    def set_cutoff_type(self, cutoff_type) -> None:
        """
        Set the cutoff type for the analysis
        """
        assert cutoff_type in (int, float), "Cutoff type must be int or float"
        self.fractional_cutoffs = cutoff_type == float

    def _sanity_check(self) -> None:
        patient_columns = list(self.patient_data.columns.values)

        # make sure survival column and grouping variable are in patient data
        def get_column_error(column) -> str:
            return f"Column {column} not present in patient data"

        # check grouping variable if it was passed
        if self.pre_grouping_variable is not None:
            assert (
                self.pre_grouping_variable in patient_columns
            ), get_column_error(self.pre_grouping_variable)

        # check all features
        for feature_group in self.feature_groups.keys():
            features = self.feature_groups[feature_group]
            for feature in features:
                assert feature in patient_columns, get_column_error(feature)

        # check there are at least |feature_groups|-1 cutoffs
        num_cutoffs = len(self.cutoffs)
        num_feature_groups = len(self.feature_groups)

        assert num_feature_groups - 1 <= num_cutoffs <= num_feature_groups

        # check cutoffs are either all integers or fractions
        cutoff_type = type(self.cutoffs[0])

        cutoff_type_error = "Cutoffs should be integers or fractions"
        assert cutoff_type in (int, float), cutoff_type_error

        # make sure cutoffs don't sum to more than num patients if integers
        cutoff_sum = sum(self.cutoffs)
        if cutoff_type == int:
            cutoff_int_error = "Integer cutoffs should not sum to greater than the number of patients"
            num_patients = self.patient_data.shape[0]
            assert cutoff_sum <= num_patients, cutoff_int_error
        # make sure cutoffs don't sum to greater than 1 if fractional
        else:
            cutoff_float_error = (
                "Fractional cutoffs should not sum to greater than 1"
            )
            assert cutoff_sum <= 1, cutoff_float_error

    def _pre_group(self) -> Dict[str, pd.DataFrame]:
        # return none if not doing pre-grouping
        if self.pre_grouping_variable is None:
            return None

        patient_pre_groups = {}

        # split patients into groups based on grouping variable
        for group in self.patient_data[self.pre_grouping_variable].unique():
            patient_pre_groups[group] = self.patient_data.loc[
                self.patient_data[self.pre_grouping_variable] == group
            ]

        return patient_pre_groups

    def _analyze(self, patients: pd.DataFrame) -> pd.DataFrame:
        ordered_group_nums = list(self.feature_groups.keys())
        ordered_group_nums.sort()
        patients_copy = patients.copy()
        patients_copy["group"] = np.nan
        total_patients = patients_copy.shape[0]

        # iterate over feature groups
        for group_num in ordered_group_nums:
            num_patients = (
                int(self.cutoffs[group_num - 1] * total_patients)
                if self.fractional_cutoffs
                else self.cutoffs[group_num - 1]
            )
            # iterate over features in groups
            for feature in self.feature_groups[group_num]:
                # sort patients by feature
                patients_copy.sort_values(
                    by=feature, inplace=True, ascending=False
                )
                # assign unsassigned patients to group
                patient_group_unassigned_mask = patients_copy["group"].isna()
                patient_group_unassigned_mask[num_patients:] = False
                patients_copy.loc[patient_group_unassigned_mask, "group"] = (
                    group_num
                )

        if self.create_remaining_group:
            # get final group number
            ordered_group_nums = list(self.feature_groups.keys())
            ordered_group_nums.sort()
            final_group_num = ordered_group_nums[-1] + 1
            # assign all unassigned patients
            patients_copy.loc[patients_copy["group"].isna(), "group"] = (
                final_group_num
            )

        return patients_copy

    def group_patients(self) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """
        Group patients based on feature groups and cutoffs
        """
        if self.pre_grouped_patients is not None:
            for pre_group in self.pre_grouped_patients.keys():
                analyzed_group = self._analyze(
                    self.pre_grouped_patients[pre_group]
                )
                self.pre_grouped_patients[pre_group] = analyzed_group
            return self.pre_grouped_patients

        analyzed_patients = self._analyze(self.patient_data)
        return analyzed_patients


def group_patients_for_survival_analysis(
    patient_data: pd.DataFrame,
    feature_groups: Dict[int, List[str]] = ANALYSISREF.DEFAULT_FEATURE_GROUPS,
    cutoffs: List[Union[int, float]] = ANALYSISREF.DEFAULT_CUTOFFS,
    pre_grouping_variable: Optional[str] = None,
) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
    """
    Group patients for survival analysis
    Args:
        patient_data: DataFrame of patient data
        feature_groups: Dictionary of feature groups
        cutoffs: List of cutoffs for each feature group
        pre_grouping_variable: Variable to use for pre-grouping
    """
    pd.set_option("chained_assignment", None)
    survival_analysis_groups_obj = SurvivalAnalysisGroups(
        patient_data,
        feature_groups,
        cutoffs,
        pre_grouping_variable,
    )
    grouped_patients = survival_analysis_groups_obj.group_patients()
    return grouped_patients
