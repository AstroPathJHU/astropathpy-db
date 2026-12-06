"""Group patients into cohorts by their highest feature values for survival analysis."""

from collections.abc import Mapping, Sequence
from itertools import chain

import numpy as np
import pandas as pd

from astropathdb.logging.exceptions import SurvivalCohortError
from astropathdb.shared._constants import ANALYSISREF


class SurvivalAnalysisGroups:
    """Validated inputs of :func:`~.group_patients_for_survival_analysis` and its grouping."""

    def __init__(
        self,
        patient_data: pd.DataFrame,
        feature_groups: Mapping[int, Sequence[str]],
        cutoffs: Sequence[float],
        pre_grouping_variable: str | None = None,
    ) -> None:
        self._patient_data = patient_data
        self._feature_groups = {
            group: list(feature_groups[group]) for group in sorted(feature_groups)
        }
        self._cutoffs = list(cutoffs)
        self._pre_grouping_variable = pre_grouping_variable
        self._validate()

    def _validate(self) -> None:
        """Check the feature columns and the cutoffs against the patient table."""
        columns = list(chain.from_iterable(self._feature_groups.values()))
        if self._pre_grouping_variable is not None:
            columns.append(self._pre_grouping_variable)
        missing = [column for column in columns if column not in self._patient_data.columns]
        if missing:
            raise SurvivalCohortError(
                SurvivalCohortError.MISSING_COLUMNS, (missing, "patient data")
            )
        #
        n_patients, n_groups = len(self._patient_data), len(self._feature_groups)
        valid = (
            len(self._cutoffs) == n_groups
            and all(cutoff >= 0 for cutoff in self._cutoffs)
            and sum(self._patient_counts(n_patients)) <= n_patients
        )
        if not valid:
            raise SurvivalCohortError(
                SurvivalCohortError.INVALID_CUTOFFS, (n_patients, self._cutoffs, n_groups)
            )

    def _patient_counts(self, n_patients: int) -> list[int]:
        """Read each cutoff as a patient count when 1 or more, else a fraction of patients."""
        return [
            round(cutoff) if cutoff >= 1 else int(cutoff * n_patients)
            for cutoff in self._cutoffs
        ]

    def _group(self, patients: pd.DataFrame) -> pd.DataFrame:
        """Add the ``group`` column; unclaimed patients take the number after the last group.

        Equal feature values are claimed in row order.
        """
        groups = np.full(len(patients), max(self._feature_groups, default=0) + 1)
        claimed = np.zeros(len(patients), dtype=bool)
        counts = self._patient_counts(len(patients))
        #
        for (group, features), count in zip(self._feature_groups.items(), counts, strict=True):
            for feature in features:
                values = patients[feature].to_numpy(dtype=float, na_value=np.nan)
                top = np.argsort(-values, kind="stable")[:count]
                top = top[~claimed[top]]
                groups[top] = group
                claimed[top] = True
        #
        return patients.assign(group=groups)

    def group_patients(self) -> pd.DataFrame | dict[str, pd.DataFrame]:
        """Group the patients, separately within each pre-grouping value when one is set.

        Returns:
            The patient table with a ``group`` column, or one such table per value of the
            pre-grouping variable.
        """
        if self._pre_grouping_variable is None:
            return self._group(self._patient_data)
        pre_groups = self._patient_data.groupby(self._pre_grouping_variable, sort=False)
        return {value: self._group(patients) for value, patients in pre_groups}


def group_patients_for_survival_analysis(
    patient_data: pd.DataFrame,
    feature_groups: Mapping[int, Sequence[str]] = ANALYSISREF.DEFAULT_FEATURE_GROUPS,
    cutoffs: Sequence[float] = ANALYSISREF.DEFAULT_CUTOFFS,
    pre_grouping_variable: str | None = None,
) -> pd.DataFrame | dict[str, pd.DataFrame]:
    """Group patients into cohorts by their highest feature values.

    Feature groups are filled in ascending order of their number. Within a group, each of
    its features claims the patients with the highest values of that feature, up to the
    group's cutoff, so a group of several features can hold more patients than its cutoff.
    A patient stays in the first group that claims them, and every patient left over forms
    one more group, numbered after the last feature group.

    Args:
        patient_data: One row per patient with a numeric column per feature.
        feature_groups: Feature columns of each group number.
        cutoffs: One cutoff per feature group, in ascending order of group number. A value
            of 1 or more is a number of patients; a value below 1 is a fraction of the
            patients.
        pre_grouping_variable: Column whose values split the patients before grouping;
            fractions then apply within each split.

    Returns:
        ``patient_data`` with an added ``group`` column, or a dictionary of such tables
        keyed by the values of ``pre_grouping_variable``.

    Raises:
        SurvivalCohortError: A feature or pre-grouping column is missing, or the cutoffs
            do not match the feature groups and the number of patients.

    Examples:
        >>> import pandas as pd
        >>> patients = pd.DataFrame({"CD8;all": [5, 1, 3, 2], "Tumor;all": [1, 9, 2, 3]})
        >>> grouped = group_patients_for_survival_analysis(
        ...     patients,
        ...     feature_groups={1: ["Tumor;all"], 2: ["CD8;all"]},
        ...     cutoffs=[1, 0.25],
        ... )
        >>> grouped["group"].tolist()
        [2, 1, 3, 3]
    """
    grouping = SurvivalAnalysisGroups(
        patient_data, feature_groups, cutoffs, pre_grouping_variable
    )
    return grouping.group_patients()
