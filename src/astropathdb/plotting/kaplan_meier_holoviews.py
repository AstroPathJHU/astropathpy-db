"""Interactive Kaplan-Meier curves of patient cohorts picked from a density table."""

from collections.abc import Sequence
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
from astropathdb.shared._docs import _docstring


@_docstring.interpd
class KaplanMeier(param.Parameterized):
    """Kaplan-Meier curves of patient cohorts picked by their densities in a density table.

    The patients with the highest densities of the adverse prognosis features form the
    adverse prognosis cohort, those with the highest densities of the favorable prognosis
    features form the favorable prognosis cohort, and the rest form the intermediate
    prognosis cohort, as :func:`~.group_patients_for_survival_analysis` assigns them. The
    curves follow the parameters, so the panel from :meth:`~.KaplanMeier.plot_survival`
    tests cutoffs, features, and fractions of fields interactively.

    Args:
        %{kaplan_meier_args}s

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
                adverse_prognosis_features=["Tumor;LAG3-"],
                favorable_prognosis_features=["CD8;LAG3+;LAG3:3of3"],
            )
            km.plot_survival()
    """

    COHORT_LABELS: ClassVar[tuple[str, ...]] = (
        "Adverse Prognosis",
        "Favorable Prognosis",
        "Intermediate Prognosis",
    )

    mrank = param.Selector(doc="Fraction of ranked fields whose densities group the patients.")
    adverse_prognosis_features = param.ListSelector(
        default=[],
        objects=[],
        doc="Density types that place a patient in the adverse prognosis cohort.",
    )
    favorable_prognosis_features = param.ListSelector(
        default=[],
        objects=[],
        doc="Density types that place a patient in the favorable prognosis cohort.",
    )
    adverse_prognosis_cutoff = param.Number(
        default=ANALYSISREF.DEFAULT_CUTOFFS[0],
        bounds=(0, None),
        doc="Patients per adverse prognosis feature; a count from 1, a fraction below 1.",
    )
    favorable_prognosis_cutoff = param.Number(
        default=ANALYSISREF.DEFAULT_CUTOFFS[1],
        bounds=(0, None),
        doc="Patients per favorable prognosis feature; a count from 1, a fraction below 1.",
    )
    default_feature_groups_selector = param.Selector(
        objects=["None", "Default 1"],
        doc="Preset of adverse and favorable prognosis features.",
    )

    def __init__(
        self,
        density_table: pd.DataFrame,
        survival_data: pd.DataFrame,
        time_col: str,
        event_col: str,
        **params,
    ) -> None:
        # set once the table fills the selectors' objects, so the preset selects from them
        selected = {
            name: params.pop(name)
            for name in (
                "mrank",
                "adverse_prognosis_features",
                "favorable_prognosis_features",
                "default_feature_groups_selector",
            )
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
            ("adverse_prognosis_features", features),
            ("favorable_prognosis_features", features),
        ):
            self.param[name].objects = objects
            self.param[name].check_on_set = True
        mrank = selected.pop("mrank", None)
        self.param.update(mrank=mranks[-1] if mrank is None else mrank, **selected)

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
        """Select the preset's prognosis features that the density table holds."""
        if self.default_feature_groups_selector != "Default 1":
            return
        available = self.param.adverse_prognosis_features.objects
        adverse, favorable = (
            [feature for feature in features if feature in available]
            for features in ANALYSISREF.DEFAULT_FEATURE_GROUPS.values()
        )
        self.param.update(
            adverse_prognosis_features=adverse, favorable_prognosis_features=favorable
        )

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
        """Cohort sizes and, when defined, the adverse against favorable log-rank p-value."""
        sizes = ", ".join(f"{label} n={len(cohort)}" for label, cohort in cohorts.items())
        adverse, favorable = (cohorts[label] for label in self.COHORT_LABELS[:2])
        if adverse.empty or favorable.empty:
            return sizes
        with np.errstate(divide="ignore", invalid="ignore"):
            pvalue = stats.logrank(self._censored(adverse), self._censored(favorable)).pvalue
        if np.isnan(pvalue):
            return sizes
        return f"{sizes}\nAdverse vs Favorable log-rank p = {pvalue:.3g}"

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
        "adverse_prognosis_features",
        "favorable_prognosis_features",
        "adverse_prognosis_cutoff",
        "favorable_prognosis_cutoff",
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
            Step curves keyed ``"Adverse Prognosis"``, ``"Favorable Prognosis"``, and
            ``"Intermediate Prognosis"``. The title gives the size of each cohort and the
            p-value of the log-rank test between the adverse and the favorable prognosis
            cohort; the p-value is left out when either is empty or no event separates them.

        Raises:
            SurvivalCohortError: The cutoffs take more patients than the tables share.
        """
        patients = group_patients_for_survival_analysis(
            self._patient_data(),
            feature_groups={
                1: self.adverse_prognosis_features,
                2: self.favorable_prognosis_features,
            },
            cutoffs=[self.adverse_prognosis_cutoff, self.favorable_prognosis_cutoff],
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
            pn.widgets.FloatInput.from_param(self.param.favorable_prognosis_cutoff),
            pn.widgets.FloatInput.from_param(self.param.adverse_prognosis_cutoff),
            self.param.default_feature_groups_selector,
            self.param.adverse_prognosis_features,
            self.param.favorable_prognosis_features,
        )
        return pn.Row(widgets, hv.DynamicMap(self._curves_or_reason))


@_docstring.interpd
def kaplan_meier_plot(
    density_table: pd.DataFrame,
    survival_data: pd.DataFrame,
    time_col: str,
    event_col: str,
    mrank: float | None = None,
    adverse_prognosis_features: Sequence[str] = (),
    favorable_prognosis_features: Sequence[str] = (),
    adverse_prognosis_cutoff: float = ANALYSISREF.DEFAULT_CUTOFFS[0],
    favorable_prognosis_cutoff: float = ANALYSISREF.DEFAULT_CUTOFFS[1],
    default_feature_groups_selector: str = "None",
    *,
    dynamic: bool = True,
) -> pn.Row | hv.NdOverlay:
    """Plot Kaplan-Meier curves of patient cohorts picked from a density table.

    The cohorts form as :class:`~.KaplanMeier` describes; use that class to read the curves
    under several parameters in turn.

    Args:
        %{kaplan_meier_args}s
        dynamic: Lay out widgets for the parameters beside curves that follow them. Set to
            ``False`` for the curves of the parameters given.

    Returns:
        The panel of :meth:`~.KaplanMeier.plot_survival` when ``dynamic``, otherwise the
        curves of :meth:`~.KaplanMeier.survival_curves`.

    Raises:
        SurvivalCohortError: A table lacks a required column or repeats a key, as for
            :class:`~.KaplanMeier`, or, without ``dynamic``, the cutoffs take more patients
            than the tables share.

    Examples:
        .. code-block:: python

            kaplan_meier_plot(
                hotspot_data,
                outcomes,
                time_col="os_months",
                event_col="died",
                mrank=0.2,
                adverse_prognosis_features=["Tumor;LAG3-"],
                favorable_prognosis_features=["CD8;LAG3+;LAG3:3of3"],
            )
    """
    km = KaplanMeier(
        density_table,
        survival_data,
        time_col,
        event_col,
        mrank=mrank,
        adverse_prognosis_features=list(adverse_prognosis_features),
        favorable_prognosis_features=list(favorable_prognosis_features),
        adverse_prognosis_cutoff=adverse_prognosis_cutoff,
        favorable_prognosis_cutoff=favorable_prognosis_cutoff,
        default_feature_groups_selector=default_feature_groups_selector,
    )
    return km.plot_survival() if dynamic else km.survival_curves()
