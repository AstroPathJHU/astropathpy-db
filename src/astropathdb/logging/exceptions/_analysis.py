"""Errors while validating the inputs of analysis methods."""

from typing import ClassVar

from astropathdb.logging.exceptions._base import AstroPathValueError
from astropathdb.shared._constants import APDBTCONST


class SurvivalCohortError(AstroPathValueError):
    """The tables or cutoffs given cannot form survival cohorts."""

    MISSING_COLUMNS: ClassVar[str] = "Columns %s are not present in the %s."
    INVALID_CUTOFFS: ClassVar[str] = (
        "Cutoffs must be one non-negative number per feature group, a patient count when 1 "
        "or more and a fraction of patients below 1, and together take no more than the %d "
        "patients. Got %s for %d feature groups."
    )
    DUPLICATE_DENSITIES: ClassVar[str] = (
        "The density table holds more than one density per sampleid, mytype, and mrank. "
        "Select one run of the table."
    )
    DUPLICATE_SAMPLES: ClassVar[str] = (
        "The survival data holds more than one row per sampleid."
    )


class MoransIInputError(AstroPathValueError):
    """An input to Moran's I names no valid value mode, distance, sample, marker, or null.

    Also raised when a frame without q-values is labeled by significance.
    """

    UNKNOWN_VALUE: ClassVar[str] = "value must be one of %s, got %r."
    NONPOSITIVE_DISTANCE: ClassVar[str] = "distance must be above 0 microns, got %r."
    DISTANCE_AT_CAP: ClassVar[str] = (
        f"distance %r microns reaches the {APDBTCONST.NEIGHBOR_CAP_PIXELS} pixel neighbor cap"
        " of sample %s; the largest allowed distance is below %.6f microns."
    )
    UNKNOWN_SAMPLE: ClassVar[str] = "samples %s are not in the %s database."
    UNKNOWN_MARKER: ClassVar[str] = "markers %s are not in the %s panel; valid markers are %s."
    UNKNOWN_NULL: ClassVar[str] = "null must be one of %s, got %r."
    NO_Q_VALUES: ClassVar[str] = (
        "local has no %r column; only a positivity result carries q-values."
    )
