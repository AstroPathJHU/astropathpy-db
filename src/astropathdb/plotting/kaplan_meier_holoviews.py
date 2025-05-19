import param
import holoviews as hv
import panel as pn

import pandas as pd
from ..analysis import group_patients_for_survival_analysis


class CutoffInput(param.Parameterized):
    cutoff = param.Number(default=7, bounds=(0, 10))


class KaplanMeier(param.Parameterized):
    """
    A class for plotting Kaplan-Meier survival curves
    """

    bad_cohort_integer_cutoff = param.Integer(
        default=7, bounds=(0, 10), doc="Cutoff for bad cohort"
    )
    good_cohort_integer_cutoff = param.Integer(
        default=7, bounds=(0, 10), doc="Cutoff for good cohort"
    )

    bad_cohort_fractional_cutoff = param.Number(
        default=0.3, bounds=(0.1, 0.9), doc="Cutoff for bad cohort"
    )
    good_cohort_fractional_cutoff = param.Number(
        default=0.3, bounds=(0.1, 0.9), doc="Cutoff for good cohort"
    )

    test_cutoff_obj = CutoffInput()

    test_cutoff_param = pn.Param(
        test_cutoff_obj.param,
        widgets={"cutoff": pn.widgets.FloatInput},
    ).servable()

    default_1 = {
        1: ["CD163;PDL1-", "Tumor;all", "Tumor;PDL1-"],
        2: [
            "Tumor;PDL1+;PDL1:1of3",
            "CD8FoxP3;all",
            "CD8FoxP3;PD1+;PD1:1of3",
            "CD8FoxP3;PD1+;PD1:2of3",
            "CD8FoxP3;PDL1-",
            "CD8FoxP3;PDL1+;PDL1:1of3",
            "CD8;PDL1+;PDL1:1of3",
        ],
    }

    default_feature_groups_selector = param.Selector(
        objects=["None", "Default 1"],
        doc="Default feature groups to use for cohort grouping",
    )

    # bad_cohort_features = param.ListSelector(
    #     default=["CD163;PDL1-", "Tumor;all", "Tumor;PDL1-"],
    #     objects=["CD163;PDL1-", "Tumor;all", "Tumor;PDL1-"],
    # )
    # good_cohort_features = param.ListSelector(
    #     default=[
    #         "Tumor;PDL1+;PDL1:1of3",
    #         "CD8FoxP3;all",
    #         "CD8FoxP3;PD1+;PD1:1of3",
    #         "CD8FoxP3;PD1+;PD1:2of3",
    #         "CD8FoxP3;PDL1-",
    #         "CD8FoxP3;PDL1+;PDL1:1of3",
    #         "CD8;PDL1+;PDL1:1of3",
    #     ],
    #     objects=[
    #         "Tumor;PDL1+;PDL1:1of3",
    #         "CD8FoxP3;all",
    #         "CD8FoxP3;PD1+;PD1:1of3",
    #         "CD8FoxP3;PD1+;PD1:2of3",
    #         "CD8FoxP3;PDL1-",
    #         "CD8FoxP3;PDL1+;PDL1:1of3",
    #         "CD8;PDL1+;PDL1:1of3",
    #     ],
    # )
    features = param.List(default=[])
    bad_cohort_features = param.ListSelector(default=[], objects=[])
    good_cohort_features = param.ListSelector(default=[], objects=[])

    # cutoff_type = param.Selector(
    #     default="Integers", objects=["Integers", "Fractional"]
    # )

    use_integer_cutoffs = param.Boolean(
        default=True,
        doc="Use integer cutoffs for cohort grouping",
    )

    patient_data = param.DataFrame()
    time_col = param.String()
    event_col = param.String()

    def __init__(self, **params):
        super().__init__(**params)
        self.param.bad_cohort_features.objects = params.get(
            "features", self.param.bad_cohort_features.objects
        )
        self.param.good_cohort_features.objects = params.get(
            "features", self.param.good_cohort_features.objects
        )
        # self.param.bad_cohort_features.objects = bad_features
        # self.param.good_cohort_features.objects = good_features
        self._sanity_check()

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

        for feature in self.features:
            assert (
                feature in columns
            ), f"Feature {feature} not present in survival data"

    # @param.depends("cutoff_type", watch=True)
    # def _update_cutoffs(self) -> None:
    #     if self.cutoff_type == "Integers":
    #         self.bad_cohort_cutoff = param.Integer(
    #             default=7, bounds=(1, 10), doc="Cutoff for bad cohort"
    #         )
    #         self.good_cohort_cutoff = param.Integer(
    #             default=7, bounds=(1, 10), doc="Cutoff for good cohort"
    #         )
    #     else:
    #         self.bad_cohort_cutoff = param.Number(
    #             default=0.3, bounds=(0.1, 0.9), doc="Cutoff for bad cohort"
    #         )
    #         self.good_cohort_cutoff = param.Number(
    #             default=0.3, bounds=(0.1, 0.9), doc="Cutoff for good cohort"
    #         )

    # def _enforce_cutoff_sums_to_one(self):
    #     if self.cutoff_type == "Fractional":
    #         sum_cutoffs = self.bad_cohort_cutoff + self.good_cohort_cutoff
    #         if sum_cutoffs > 1:
    #             self.bad_cohort_cutoff = 1 - self.good_cohort_cutoff

    # @param.depends("bad_cohort_cutoff", "good_cohort_cutoff", watch=True)
    # def _enforce_cutoff_behavior(self):
    #     if self.good_cohort_cutoff >= 1:
    #         self.good_cohort_cutoff = int(self.good_cohort_cutoff)
    #     if self.bad_cohort_cutoff >= 1:
    #         self.bad_cohort_cutoff = int(self.bad_cohort_cutoff)
    #     if self.good_cohort_cutoff <= 0:
    #         self.good_cohort_cutoff = 0.1
    #     if self.bad_cohort_cutoff <= 0:
    #         self.bad_cohort_cutoff = 0.1
    #     if (
    #         self.good_cohort_cutoff < 1
    #         and self.bad_cohort_cutoff < 1
    #         and self.good_cohort_cutoff + self.bad_cohort_cutoff > 1
    #     ):
    #         self.bad_cohort_cutoff = 1 - self.good_cohort_cutoff

    @param.depends("default_feature_groups_selector", watch=True)
    def _update_feature_groups(self):
        """
        Update the feature groups based on the selected feature group
        """
        if self.default_feature_groups_selector == "Default 1":
            self.bad_cohort_features = self.default_1[1]
            self.good_cohort_features = self.default_1[2]

    @param.depends(
        "bad_cohort_integer_cutoff",
        "good_cohort_integer_cutoff",
        "bad_cohort_fractional_cutoff",
        "good_cohort_fractional_cutoff",
        "patient_data",
        "use_integer_cutoffs",
        # "cutoff_type",
        watch=True,
    )
    def _group_patients(
        self,
        bad_cohort_cutoff,
        good_cohort_cutoff,
        bad_cohort_features,
        good_cohort_features,
    ):
        return group_patients_for_survival_analysis(
            patient_data=self.patient_data,
            cutoffs=[bad_cohort_cutoff, good_cohort_cutoff],
            feature_groups={
                1: bad_cohort_features,
                2: good_cohort_features,
            },
        )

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

    @param.depends(
        "bad_cohort_integer_cutoff",
        "good_cohort_integer_cutoff",
        "bad_cohort_fractional_cutoff",
        "good_cohort_fractional_cutoff",
        "bad_cohort_features",
        "good_cohort_features",
        "patient_data",
        "use_integer_cutoffs",
        watch=True,
    )
    def _plot_survival_overlay(self) -> hv.Overlay:
        if self.use_integer_cutoffs:
            bad_cohort_cutoff = self.bad_cohort_integer_cutoff
            good_cohort_cutoff = self.good_cohort_integer_cutoff
        else:
            bad_cohort_cutoff = self.bad_cohort_fractional_cutoff
            good_cohort_cutoff = self.good_cohort_fractional_cutoff

        patient_groups = self._group_patients(
            bad_cohort_cutoff=bad_cohort_cutoff,
            good_cohort_cutoff=good_cohort_cutoff,
            bad_cohort_features=self.bad_cohort_features,
            good_cohort_features=self.good_cohort_features,
        )
        curves = {}
        groups = patient_groups["group"].unique()
        groups.sort()
        for group in groups:
            patients = patient_groups[patient_groups["group"] == group]
            survival_data = self._calculate_survival(patients)
            label = (
                "Bad Cohort"
                if group == 1
                else "Good Cohort" if group == 2 else "Intermediate Cohort"
            )
            curve = hv.Curve(survival_data, "time", "survival").opts(
                xlabel="Time (months)",
                ylabel="Survival Rate",
                interpolation="steps-post",
                ylim=(0, 1),
            )
            curves[label] = curve
        return hv.NdOverlay(curves).opts(
            title="Kaplan-Meier Survival Curves",
            legend_position="right",
            show_legend=True,
            width=600,
            height=400,
        )

    def plot_survival(self):
        """
        Plot the survival curves for the cohorts as dynamic map
        """
        surival_dmap = hv.DynamicMap(self._plot_survival_overlay)
        return pn.Row(
            pn.Column(
                self.param.bad_cohort_integer_cutoff,
                self.param.good_cohort_integer_cutoff,
                self.param.bad_cohort_fractional_cutoff,
                self.param.good_cohort_fractional_cutoff,
                self.param.use_integer_cutoffs,
                self.param.default_feature_groups_selector,
                self.param.bad_cohort_features,
                self.param.good_cohort_features,
                self.test_cutoff_param,
            ),
            surival_dmap,
        )
