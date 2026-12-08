"""Colors of the groups drawn by the plotting classes."""

from collections.abc import Hashable, Mapping, Sequence
from itertools import cycle

PALETTE: tuple[str, ...] = (
    "#0072B2",
    "#D55E00",
    "#009E73",
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
    "#F0E442",
    "#000000",
)
# the Okabe-Ito colorblind-safe palette


def group_colors(
    colors: Mapping[Hashable, str], groups: Sequence[Hashable]
) -> dict[Hashable, str]:
    """Color of each group, in drawing order.

    The groups ``colors`` lists come first in its colors and order, including any not among
    ``groups``; the rest follow in the palette colors ``colors`` leaves unused.
    """
    unused = [color for color in PALETTE if color not in colors.values()]
    unlisted = [group for group in groups if group not in colors]
    palette = cycle(unused or PALETTE)
    return {**colors, **dict(zip(unlisted, palette, strict=False))}
