"""
Class for performing survival analyses
"""

import pandas as pd
from typing import Optional, Dict, List

class SurvivalAnalysis:
    """
    class for performing survival analyses
    """
    
    def __init__(
        self,
        patient_data: pd.Dataframe,
        feature_groups: Dict[int, List[str]] , 
        survival_column: str,
        censor_column: str,
        cutoffs: List[int | float]
        pre_grouping_variable: Optional[str],
    ):
        self.patient_data = patient_data
        self.feature_groups = feature_groups
        self.survival_column = survival_column
        self.censor_column = censor_column
        self.cutoffs = cutoffs
        self.pre_grouping_variable = grouping_variable
        
        self._sanity_check()
        self.pre_grouped_patients = self._pre_group()
        
    
    def _sanity_check(self) -> None:
        patient_columns = list(patient_data.columns.values)
        # make sure survival column and grouping variable are in patient data
        def get_column_error(column)->str:
            return f"Column {column} not present in patient data"
        
        # check survival column
        assert self.survival_column in patient_columns, get_column_error(self.survival_column)
        
        # check censor columns
        assert self.censor_column in patient_columns, get_column_error(self.censor_column)
        
        # check grouping variable if it was passed
        if self.grouping_variable is not None:
            assert self.grouping_variable in patient_columns, get_column_error(self.grouping_variable)
        
        # check all features
        for feature_group in feature_groups.keys():
            features = feature_groups[feature_group]
            for feature in features:
                assert feature in patient_columns, get_column_error(feature)
        
        # check there are at least |feature_groups|-1 cutoffs
        num_cutoffs = len(self.cutoffs)
        num_feature_groups = len(self.feature_groups)
        assert num_cutoffs <= num_feature_groups and num_cutoffs >=  num_feature_groups - 1
        
        # check cutoffs are either all integers or fractions
        cutoff_type = type(self.cutoffs[0])
        
        cutoff_type_error = "Cutoffs should be integers or fractions"
        assert cutoff_type == int or cutoff_type == float, cutoff_type_error
        
        cutoff_sum = sum(cutoffs)
        # make sure cutoffs don't sum to more than num patients if integers
        if cutoff_type == int:
            cutoff_int_error = "Integer cutoffs should not sum to greater than the number of patients"
            num_patients = self.patient_data.shape[0]
            assert cutoff_sum <= num_patients, cutoff_int_error
        # make sure cutoffs don't sum to greater than 1 if fractional
        else:
            cutoff_float_error = "Fractional cutoffs should not sum to greater than 1"
            assert cutoff_sum <= 1, cutoff_float_error
        
    def _pre_group(self) -> Dict[str, pd.Dataframe]
        # return none if not doing pre-grouping
        if self.pre_grouping_variable is None:
            return None
        
        patient_pre_groups = {}
        
        # split patients into groups based on grouping variable
        for group in self.patient_data[self.grouping_variable].unique()
            patient_pre_groups[group] = self.patient_data.loc[self.patient_data[self.grouping_variable] == group]
        
        return patient__pre_groups 
        
            
    def _analyze(self, patients: pd.Dataframe) -> pd.Dataframe:
        # iterate over feature groups
            # iterate over features in groups
                # sort patients by feature
                # x gets cutoff[group] or cutoff * num_patients
                # take top x patients
                # remove patients in previous cohorts
                # add those patients to cohort with added column for group #
        
    
    def survival_analysis(self)
        if self._pre_grouped_patients is not None:
            for pre_group in self._pre_grouped_patients.keys()
                analyzed_group = self._analyze(self._pre_grouped_patients[pre_group])
                
        

    
def survival_analysis() -> pd.Dataframe:
    pass