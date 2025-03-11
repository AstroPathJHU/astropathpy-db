import param
import holoviews as hv

import pandas as pd
from ..analysis import group_patients_for_survival_analysis


class KaplanMeier(param.Parameterized):

    bad_cohort_cutoff = param.Integer(
        default=7, bounds=(1, 10), doc="Cutoff for bad cohort"
    )
    good_cohort_cutoff = param.Integer(
        default=7, bounds=(1, 10), doc="Cutoff for good cohort"
    )
    patient_data = param.DataFrame()
    time_col = param.String()
    event_col = param.String()

    def __init__(self, **params):
        super().__init__(**params)
        self._sanity_check()

    @param.depends("bad_cohort_cutoff", "good_cohort_cutoff", "patient_data")
    def _group_patients(self, bad_cohort_cutoff, good_cohort_cutoff):
        return group_patients_for_survival_analysis(
            patient_data=self.patient_data,
            cutoffs=[bad_cohort_cutoff, good_cohort_cutoff],
        )

    def _sanity_check(self) -> None:
        """
        Check that the survival data has the necessary columns
        """
        columns = list(self.patient_data.columns.values)
        assert (
            self.time_col in columns
        ), f"Column {self.time_col} not present in survival data"
        assert (
            self.event_col in columns
        ), f"Column {self.event_col} not present in survival data"

    @param.depends("time_col", "event_col", "patient_data")
    def _calculate_survival(self, patient_group: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate the survival curve for a group of patients
        """
        patient_group.sort_values(self.time_col, inplace=True)
        times = []
        estimates = []
        total_patients = patient_group.shape[0]
        num_surviving = total_patients
        times.append(0)
        estimates.append(1)
        for i, row in patient_group.iterrows():
            time = row[self.time_col]
            event = row[self.event_col]
            if event == 0:
                num_surviving -= 1
                times.append(time)
                estimates.append(num_surviving / patient_group.shape[0])
        times.append(patient_group[self.time_col].max())
        estimates.append(estimates[-1])
        return pd.DataFrame({"time": times, "survival": estimates})

    @param.depends("bad_cohort_cutoff", "good_cohort_cutoff", "patient_data")
    def plot_survival(self) -> hv.Overlay:
        patient_groups = self._group_patients(
            bad_cohort_cutoff=self.bad_cohort_cutoff,
            good_cohort_cutoff=self.good_cohort_cutoff,
        )
        curves = []
        groups = patient_groups["group"].unique()
        groups.sort()
        for group in groups:
            patients = patient_groups[patient_groups["group"] == group]
            survival_data = self._calculate_survival(patients)
            curve = hv.Curve(survival_data, "time", "survival").opts(
                xlabel="Time (months)",
                ylabel="Survival Rate",
                interpolation="steps-post",
                ylim=(0, 1),
            )
            curves.append(curve)
        return hv.Overlay(curves)
