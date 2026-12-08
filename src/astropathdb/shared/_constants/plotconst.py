"""constants used for plotting."""

from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class SavePlotTemplates:
    """define the templates for the save_plot function."""

    PAGE_TEMPLATE: ClassVar[str] = """\
    {% block preamble %}
    <style>
    html, body {
        box-sizing: border-box;
        width: max-content;
        height: max-content;
        margin: 0;
        border: 0;
        padding: 0;
        overflow: hidden;
        background: white;
    }
    </style>
    {% endblock %}
    """
    # The page shrinks to its content, so a plot wider or taller than the browser window
    # is laid out and captured whole, over a white page.
