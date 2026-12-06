"""Interactive Kaplan-Meier curves of patient cohorts picked from a density table."""

from textwrap import fill
from typing import ClassVar

import holoviews as hv
import numpy as np
import pandas as pd
import panel as pn
import param
from scipy import stats
from sidus.plotting.hv_plot import ensure_backend

from astropathdb.analysis import group_patients_for_survival_analysis
from astropathdb.logging.exceptions import SurvivalCohortError
from astropathdb.shared._constants import ANALYSISREF


class KaplanMeier(param.Parameterized):
    """Kaplan-Meier curves of patient cohorts picked by their densities in a density table.

    The patients with the highest densities of the bad cohort features form the bad cohort,
    those with the highest densities of the good cohort features form the good cohort, and
    the rest form the intermediate cohort, as
    :func:`~.group_patients_for_survival_analysis` assigns them. The curves follow the
    parameters, so the panel from :meth:`~.KaplanMeier.plot_survival` tests cutoffs,
    features, and fractions of fields interactively.

    Args:
        density_table: Density table with the columns ``sampleid``, ``mytype``, ``dens``,
            and ``mrank``, holding one density per sample, ``mytype``, and ``mrank``.
        survival_data: One row per sample with the columns ``sampleid``, ``time_col``, and
            ``event_col``. Samples without a time or an event are left out.
        time_col: Column of ``survival_data`` with the follow-up time.
        event_col: Column of ``survival_data`` that is 1 where the event was observed and 0
            where the follow-up was censored.
        mrank: Fraction of ranked fields whose densities group the patients. Defaults to
            the largest in the table.
        bad_cohort_features: Each ``mytype`` whose highest densities place a patient in the
            bad cohort.
        good_cohort_features: Each ``mytype`` whose highest densities place a patient in
            the good cohort.
        bad_cohort_cutoff: Patients that each bad cohort feature places; a number of
            patients when 1 or more, a fraction of the patients below 1.
        good_cohort_cutoff: Patients that each good cohort feature places, read as
            ``bad_cohort_cutoff`` is.
        default_feature_groups_selector: ``"Default 1"`` selects a preset of bad and good
            cohort features, limited to those in the table.

    Raises:
        SurvivalCohortError: A table lacks a required column, or holds more than one row
            per sample or more than one density per sample, ``mytype``, and ``mrank``.

    Examples:
        .. code-block:: python

            km = KaplanMeier(
                hotspot_data,
                outcomes,
                time_col="os_months",
                event_col="died",
                mrank=0.2,
                bad_cohort_features=["Tumor;LAG3-"],
                good_cohort_features=["CD8;LAG3+;LAG3:3of3"],
            )
            km.plot_survival()
    """

    COHORT_LABELS: ClassVar[tuple[str, ...]] = (
        "Bad Cohort",
        "Good Cohort",
        "Intermediate Cohort",
    )

    mrank = param.Selector(doc="Fraction of ranked fields whose densities group the patients.")
    bad_cohort_features = param.ListSelector(
        default=[], objects=[], doc="Density types that place a patient in the bad cohort."
    )
    good_cohort_features = param.ListSelector(
        default=[], objects=[], doc="Density types that place a patient in the good cohort."
    )
    bad_cohort_cutoff = param.Number(
        default=ANALYSISREF.DEFAULT_CUTOFFS[0],
        bounds=(0, None),
        doc="Patients each bad cohort feature places; a count from 1, a fraction below 1.",
    )
    good_cohort_cutoff = param.Number(
        default=ANALYSISREF.DEFAULT_CUTOFFS[1],
        bounds=(0, None),
        doc="Patients each good cohort feature places; a count from 1, a fraction below 1.",
    )
    default_feature_groups_selector = param.Selector(
        objects=["None", "Default 1"], doc="Preset of bad and good cohort features."
    )

    def __init__(
        self,
        density_table: pd.DataFrame,
        survival_data: pd.DataFrame,
        time_col: str,
        event_col: str,
        **params,
    ) -> None:
        selected = {
            name: params.pop(name)
            for name in ("mrank", "bad_cohort_features", "good_cohort_features")
            if name in params
        }
        super().__init__(**params)
        ensure_backend("bokeh")
        #
        self._time_col, self._event_col = time_col, event_col
        self._validate_tables(density_table, survival_data)
        self._densities = density_table
        self._survival = survival_data.set_index("sampleid")[[time_col, event_col]].dropna()
        #
        mranks = sorted(self._densities["mrank"].unique().tolist())
        features = sorted(self._densities["mytype"].unique().tolist())
        for name, objects in (
            ("mrank", mranks),
            ("bad_cohort_features", features),
            ("good_cohort_features", features),
        ):
            self.param[name].objects = objects
            self.param[name].check_on_set = True
        self.param.update(mrank=selected.pop("mrank", mranks[-1]), **selected)

    def _validate_tables(
        self, density_table: pd.DataFrame, survival_data: pd.DataFrame
    ) -> None:
        """Check each table for its columns and for one row per key."""
        tables = (
            (density_table, ["sampleid", "mytype", "dens", "mrank"], "density table"),
            (survival_data, ["sampleid", self._time_col, self._event_col], "survival data"),
        )
        for table, columns, name in tables:
            missing = [column for column in columns if column not in table.columns]
            if missing:
                raise SurvivalCohortError(SurvivalCohortError.MISSING_COLUMNS, (missing, name))
        if density_table.duplicated(["sampleid", "mytype", "mrank"]).any():
            raise SurvivalCohortError(SurvivalCohortError.DUPLICATE_DENSITIES)
        if not survival_data["sampleid"].is_unique:
            raise SurvivalCohortError(SurvivalCohortError.DUPLICATE_SAMPLES)

    @param.depends("default_feature_groups_selector", watch=True)
    def _select_default_feature_groups(self) -> None:
        """Select the preset's bad and good cohort features that the density table holds."""
        if self.default_feature_groups_selector != "Default 1":
            return
        available = self.param.bad_cohort_features.objects
        bad, good = (
            [feature for feature in features if feature in available]
            for features in ANALYSISREF.DEFAULT_FEATURE_GROUPS.values()
        )
        self.param.update(bad_cohort_features=bad, good_cohort_features=good)

    def _patient_data(self) -> pd.DataFrame:
        """Densities at the selected ``mrank``, one row per patient, beside their survival."""
        at_rank = self._densities[self._densities["mrank"] == self.mrank]
        wide = at_rank.pivot(index="sampleid", columns="mytype", values="dens")
        return wide.join(self._survival, how="inner")

    def _censored(self, cohort: pd.DataFrame) -> stats.CensoredData:
        """Follow-up times of a cohort, right-censored where no event was observed."""
        times = cohort[self._time_col].to_numpy(dtype=float)
        observed = cohort[self._event_col].to_numpy(dtype=bool)
        return stats.CensoredData.right_censored(times, ~observed)

    def _survival_curve(self, cohort: pd.DataFrame) -> pd.DataFrame:
        """Product-limit survival of a cohort, from time zero to its last follow-up."""
        survival = stats.ecdf(self._censored(cohort)).sf
        return pd.DataFrame(
            {"time": [0.0, *survival.quantiles], "survival": [1.0, *survival.probabilities]}
        )

    def _title(self, cohorts: dict[str, pd.DataFrame]) -> str:
        """Cohort sizes and, when it is defined, the bad against good log-rank p-value."""
        sizes = ", ".join(f"{label} n={len(cohort)}" for label, cohort in cohorts.items())
        bad, good = (cohorts[label] for label in self.COHORT_LABELS[:2])
        if bad.empty or good.empty:
            return sizes
        with np.errstate(divide="ignore", invalid="ignore"):
            pvalue = stats.logrank(self._censored(bad), self._censored(good)).pvalue
        if np.isnan(pvalue):
            return sizes
        return f"{sizes}\nBad vs Good log-rank p = {pvalue:.3g}"

    def _overlay(self, curves: dict[str, pd.DataFrame], title: str) -> hv.NdOverlay:
        """Step curves of the cohorts under one title."""
        time = hv.Dimension("time", label=self._time_col)
        survival = hv.Dimension("survival", label="Survival probability")
        steps = {
            label: hv.Curve(curve, time, survival).opts(
                interpolation="steps-post", ylim=(0, 1)
            )
            for label, curve in curves.items()
        }
        return hv.NdOverlay(steps, kdims="cohort").opts(
            title=title, legend_position="right", show_legend=True, width=600, height=400
        )

    @param.depends(
        "mrank",
        "bad_cohort_features",
        "good_cohort_features",
        "bad_cohort_cutoff",
        "good_cohort_cutoff",
    )
    def _curves_or_reason(self) -> hv.NdOverlay:
        """The survival curves, or empty curves titled with why the cohorts cannot form."""
        try:
            return self.survival_curves()
        except SurvivalCohortError as error:
            empty = pd.DataFrame({"time": [], "survival": []})
            return self._overlay(
                dict.fromkeys(self.COHORT_LABELS, empty), fill(str(error), 80)
            )

    def survival_curves(self) -> hv.NdOverlay:
        """Kaplan-Meier curve of each cohort under the current parameters.

        Returns:
            Step curves keyed ``"Bad Cohort"``, ``"Good Cohort"``, and
            ``"Intermediate Cohort"``. The title gives the size of each cohort and the
            p-value of the log-rank test between the bad and the good cohort; the p-value
            is left out when either is empty or no event separates them.

        Raises:
            SurvivalCohortError: The cutoffs take more patients than the tables share.
        """
        patients = group_patients_for_survival_analysis(
            self._patient_data(),
            feature_groups={1: self.bad_cohort_features, 2: self.good_cohort_features},
            cutoffs=[self.bad_cohort_cutoff, self.good_cohort_cutoff],
        )
        cohorts = {
            label: patients[patients["group"] == group]
            for group, label in enumerate(self.COHORT_LABELS, 1)
        }
        curves = {label: self._survival_curve(cohort) for label, cohort in cohorts.items()}
        return self._overlay(curves, self._title(cohorts))

    def plot_survival(self) -> pn.Row:
        """Lay out the parameter widgets beside survival curves that follow them.

        Returns:
            Widgets for the fraction of fields, the cohort cutoffs, the feature preset,
            and the cohort features, beside the curves of
            :meth:`~.KaplanMeier.survival_curves`. A cutoff the cohorts cannot form under
            is reported in the plot title.
        """
        widgets = pn.Column(
            pn.widgets.Select.from_param(self.param.mrank, name="Fraction of fields"),
            pn.widgets.FloatInput.from_param(self.param.good_cohort_cutoff),
            pn.widgets.FloatInput.from_param(self.param.bad_cohort_cutoff),
            self.param.default_feature_groups_selector,
            self.param.bad_cohort_features,
            self.param.good_cohort_features,
        )
        return pn.Row(widgets, hv.DynamicMap(self._curves_or_reason))
