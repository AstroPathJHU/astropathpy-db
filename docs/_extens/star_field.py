"""Draw the star-field image behind the docs home page hero and title band.

This writes ``stars-dark.svg`` into ``_figs``. ``html_static_path`` in conf.py copies it into the
site's ``_static``, where the stylesheets in ``_static/css`` tile it. Run it by hand from the
repository root after changing the sky or the colors, and commit the image::

    uv run python docs/_extens/star_field.py

The seed is fixed, so every run draws the same sky.
"""

# pylint: skip-file

import pathlib
import random

OUTDIR = pathlib.Path(__file__).resolve().parents[1] / "_figs"
#
# Wide enough that the tile rarely repeats on screen; tokens.css sizes the tile to match.
WIDTH, HEIGHT = 1600, 900
STARS_PER_PIXEL = 1 / 1900
SEED = 11
#
# The reach of the widest glow or spike: a star this close to an edge is drawn on the opposite
# edge too, so the tile repeats without a seam.
EDGE = 14


def _draw_sky(rng: random.Random) -> list[tuple[float, float, str, float, float, float]]:
    """Place the stars, most faint and a few bright, as the night sky spreads them.

    Returns:
        One ``(x, y, tier, hue, size, brightness)`` tuple per drawn star, the copies across
        the tile's edges included. ``tier`` is ``faint``, ``mid`` or ``bright``; ``hue``,
        ``size`` and ``brightness`` are rolls in [0, 1) that :class:`~.StarImage` draws with.
    """
    stars = []
    for _ in range(int(WIDTH * HEIGHT * STARS_PER_PIXEL)):
        x, y = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT)
        roll = rng.random()
        tier = "faint" if roll < 0.68 else "mid" if roll < 0.93 else "bright"
        rolls = (rng.random(), rng.random(), rng.random())
        stars.extend(
            (x + dx, y + dy, tier, *rolls)
            for dx in (-WIDTH, 0, WIDTH)
            for dy in (-HEIGHT, 0, HEIGHT)
            if -EDGE < x + dx < WIDTH + EDGE and -EDGE < y + dy < HEIGHT + EDGE
        )
    return stars


class StarImage:
    """The star field in one set of colors.

    Args:
        colors: The ``(faint, mid, bright, tint, warm)`` star colors. A few mid and bright
            stars take the tint or the warm color in place of their tier's.
        faint_opacity: The lowest opacity of a faint star, and how far above it one can be.
        mid_opacity: The lowest opacity of a mid star, and how far above it one can be.
        glow_opacity: The opacity at the center of a bright star's glow.
        spike_opacity: The opacity at the center of a bright star's diffraction spikes.
    """

    def __init__(
        self,
        colors: tuple[str, str, str, str, str],
        faint_opacity: tuple[float, float],
        mid_opacity: tuple[float, float],
        glow_opacity: float,
        spike_opacity: float,
    ) -> None:
        self.colors = colors
        self.faint_opacity = faint_opacity
        self.mid_opacity = mid_opacity
        self.glow_opacity = glow_opacity
        self.spike_opacity = spike_opacity

    def _defs(self) -> str:
        """The radial gradients that fade a bright star's glow and spikes to nothing."""
        bright, warm = self.colors[2], self.colors[4]
        fades = (
            ("glow", bright, self.glow_opacity),
            ("glow-warm", warm, 0.35),
            ("spike", bright, self.spike_opacity),
        )
        gradients = "".join(
            f'<radialGradient id="{name}"><stop offset="0" stop-color="{color}" stop-opacity="{opacity}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
            for name, color, opacity in fades
        )
        return f"<defs>{gradients}</defs>"

    def _star(
        self, x: float, y: float, tier: str, hue: float, size: float, brightness: float
    ) -> str:
        """One star's SVG: a dot, with a glow and sometimes spikes when it is bright."""
        faint, mid, bright, tint, warm = self.colors
        if tier == "faint":
            low, spread = self.faint_opacity
            color, radius, opacity = faint, 0.55 + 0.3 * size, low + spread * brightness
        elif tier == "mid":
            low, spread = self.mid_opacity
            color, radius, opacity = mid, 0.9 + 0.4 * size, low + spread * brightness
        else:
            color, radius, opacity = bright, 1.2 + 0.5 * size, 0.95
        #
        if tier != "faint" and hue < 0.14:
            color = tint
        elif tier != "faint" and hue > 0.93:
            color = warm
        #
        parts = []
        if tier == "bright":
            glow = "glow-warm" if color == warm else "glow"
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.5 + 2 * brightness:.1f}" fill="url(#{glow})"/>'
            )
            if size > 0.55:
                reach = 7 + 5 * brightness
                parts.append(
                    f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{reach:.1f}" ry="0.45" fill="url(#spike)"/>'
                    f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="0.45" ry="{reach:.1f}" fill="url(#spike)"/>'
                )
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.2f}" fill="{color}" fill-opacity="{opacity:.2f}"/>'
        )
        return "".join(parts)

    def render(self, stars: list[tuple[float, float, str, float, float, float]]) -> str:
        """The whole tile as an SVG document.

        Args:
            stars: The sky from :func:`~._draw_sky`.
        """
        body = "".join(self._star(*star) for star in stars)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}">{self._defs()}{body}</svg>'
        )


# White stars on black, a few tinted lavender or warm.
DARK = StarImage(
    colors=("#ffffff", "#f1ecff", "#ffffff", "#c9b6f7", "#ffd9b8"),
    faint_opacity=(0.4, 0.35),
    mid_opacity=(0.6, 0.35),
    glow_opacity=0.4,
    spike_opacity=0.8,
)


def main() -> None:
    """Write the image into ``_figs``."""
    (OUTDIR / "stars-dark.svg").write_text(DARK.render(_draw_sky(random.Random(SEED))))


if __name__ == "__main__":
    main()
