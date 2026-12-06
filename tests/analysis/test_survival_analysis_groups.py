"""Tests for grouping patients into survival cohorts."""

import pytest

from astropathdb.analysis import group_patients_for_survival_analysis
from astropathdb.logging.exceptions import SurvivalCohortError


class TestGroupPatientsForSurvivalAnalysis:
    """Patients grouped by their highest feature values, the rest in one more group."""

    @pytest.mark.parametrize(
        ("cutoffs", "expected"),
        [
            ([2, 1], [1, 1, 3, 3, 3, 2]),
            ([0.5, 0.2], [1, 1, 1, 3, 3, 2]),
            ([2.0, 0.5], [1, 1, 3, 2, 2, 2]),
        ],
        ids=["counts", "fractions", "count-and-fraction"],
    )
    def test_groups_take_top_patients_when_cutoffs_vary(self, patient_data, cutoffs, expected):
        """A cutoff of 1 or more counts patients, one below 1 takes that fraction of them."""
        feature_groups = {1: ["Tumor;all"], 2: ["CD8;all"]}
        grouped = group_patients_for_survival_analysis(patient_data, feature_groups, cutoffs)

        assert grouped["group"].tolist() == expected

    def test_first_group_keeps_patient_when_groups_overlap(self, patient_data):
        """Each feature of a group places its own top patients; a placed patient stays put."""
        feature_groups = {1: ["Tumor;all", "CD8;all"], 2: ["CD8;all"]}
        grouped = group_patients_for_survival_analysis(patient_data, feature_groups, [1, 2])

        assert grouped["group"].tolist() == [1, 3, 3, 3, 2, 1]

    def test_fractions_apply_per_split_when_pre_grouped(self, patient_data):
        """A pre-grouping column returns one table per value, each grouped on its own."""
        grouped = group_patients_for_survival_analysis(
            patient_data, {1: ["Tumor;all"]}, [0.5], pre_grouping_variable="site"
        )

        groups = {site: patients["group"].tolist() for site, patients in grouped.items()}
        assert groups == {"a": [1, 2, 2], "b": [1, 2, 2]}

    @pytest.mark.parametrize(
        ("feature_groups", "cutoffs", "match"),
        [
            ({1: ["Missing;all"]}, [1], "not present"),
            ({1: ["Tumor;all"], 2: ["CD8;all"]}, [4, 4], "Cutoffs must be"),
            ({1: ["Tumor;all"], 2: ["CD8;all"]}, [1], "Cutoffs must be"),
            ({1: ["Tumor;all"]}, [-1], "Cutoffs must be"),
        ],
        ids=["unknown-feature", "more-than-patients", "cutoff-per-group", "negative"],
    )
    def test_grouping_raises_when_inputs_mismatch(
        self, patient_data, feature_groups, cutoffs, match
    ):
        """An unknown feature or cutoffs that do not fit the groups and patients raise."""
        with pytest.raises(SurvivalCohortError, match=match):
            group_patients_for_survival_analysis(patient_data, feature_groups, cutoffs)
