"""Errors in the inputs of analysis functions."""

from typing import ClassVar

from astropathdb.logging.exceptions._base import AstroPathValueError
from astropathdb.shared._constants import APDBTCONST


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
