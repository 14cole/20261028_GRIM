"""Ticks whose numbers stay apart on the short axis of a narrow or flat plot."""
from __future__ import annotations

import numpy as np
from matplotlib.textpath import text_to_path
from matplotlib.ticker import MaxNLocator


class SpacedLocator(MaxNLocator):
    """Automatic ticks, fewer where their numbers would run into each other.

    Matplotlib puts at least two ticks on an axis, however short it is.
    """

    def __init__(self, nbins="auto", steps=(1, 2, 2.5, 5, 10)):
        super().__init__(nbins=nbins, steps=steps)

    def __call__(self):
        ticks = np.asarray(super().__call__())
        low, high = sorted(self.axis.get_view_interval())
        shown = ticks[(ticks >= low) & (ticks <= high)]
        if len(shown) < 2 or self._fit(shown):
            return ticks
        # Both ends say more about the scale than their neighbours.
        for step in range(2, len(shown)):
            fewer = shown[(len(shown) - 1) % step // 2::step]
            if len(fewer) > 1 and self._fit(fewer):
                return fewer
        return shown[[np.argmin(np.abs(shown - (low + high) / 2.0))]]

    def _fit(self, ticks):
        label = self.axis.majorTicks[0].label1
        size = label.get_fontsize()
        texts = self.axis.get_major_formatter().format_ticks(ticks)
        points = 72.0 / self.axis.get_figure(root=True).dpi
        if self.axis.axis_name == "x":
            length = self.axis.axes.bbox.width * points
            extents = np.array([text_to_path.get_text_width_height_descent(
                text, label.get_fontproperties(), ismath="$" in text)[0] for text in texts])
        else:
            length = self.axis.axes.bbox.height * points
            extents = np.full(len(texts), size)
        places = np.sort(self.axis.get_transform().transform(ticks) * length / np.ptp(self.axis.get_view_interval()))
        return bool(np.all(np.diff(places) >= (extents[1:] + extents[:-1]) / 2.0 + 0.3 * size))


def space_ticks(axes):
    """Keep the numbers on both axes of an image apart, however narrow it is."""
    axes.xaxis.set_major_locator(SpacedLocator())
    axes.yaxis.set_major_locator(SpacedLocator())
