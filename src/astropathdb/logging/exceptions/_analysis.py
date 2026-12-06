"""Errors while validating the inputs of analysis methods."""

from typing import ClassVar

from astropathdb.logging.exceptions._base import AstroPathValueError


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
