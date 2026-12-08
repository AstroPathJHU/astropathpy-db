"""Errors while validating the inputs of plotting classes and saving their plots."""

from typing import ClassVar

from astropathdb.logging.exceptions._base import AstroPathValueError


class CountTableError(AstroPathValueError):
    """The count table given cannot be drawn as one bar per patient."""

    MISSING_SAMPLEID: ClassVar[str] = (
        "The count table has no 'sampleid' column. Got the columns %s."
    )


class DistanceProfileError(AstroPathValueError):
    """The density table given cannot be drawn as density profiles over distance."""

    MISSING_COLUMNS: ClassVar[str] = (
        "The density table lacks the columns %s. Got the columns %s."
    )


class PlotExportError(AstroPathValueError):
    """No browser is available to save a plot as a PNG image.

    Raised when selenium is not installed, or when selenium cannot start Chrome.
    """

    SELENIUM_MISSING: ClassVar[str] = (
        "Saving a plot as PNG requires the 'selenium' package; install it with "
        "'pip install selenium'. Got %r."
    )
    BROWSER_MISSING: ClassVar[str] = (
        "Saving a plot as PNG requires Google Chrome or Chromium, which selenium could not "
        "start; install Chrome, or set 'panel.state.webdriver' to a running driver. Got %s."
    )

    def __init__(self, error: Exception) -> None:
        msg = self.SELENIUM_MISSING if isinstance(error, ImportError) else self.BROWSER_MISSING
        super().__init__(msg, error)
