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
        grouping_variable: Optional[str],
    ):
        self.patient_data = patient_data
        self.feature_groups = feature_groups
        self.survival_column = survival_column
        self.censor_column = censor_column
        self.cutoffs = cutoffs
        self.grouping_variable = grouping_variable
        
        self._sanity_check()
    
    def _sanity_check(self):
        patient_columns = list(patient_data.columns.values)
        # make sure survival column and grouping variable are in patient data
        def get_column_error(column)->str:
            return f"Column {column} not present in patient data"
        
        assert self.survival_column in patient_columns, get_column_error(self.survival_column)
        
        assert self.censor_column in patient_columns, get_column_error(self.censor_column)
        
        if self.grouping_variable is not None:
            assert self.grouping_variable in patient_columns, get_column_error(self.grouping_variable)
        
        for feature_group in feature_groups.keys():
            features = feature_groups[feature_group]
            for feature in features:
                assert feature in patient_columns, get_column_error(feature)
                
        

    
def survival_analysis():
    pass