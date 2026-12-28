"""Legends beside the panels of an analysis, where they cover no curve."""
from __future__ import annotations

import textwrap

from matplotlib.layout_engine import ConstrainedLayoutEngine

from GRIM_Backend.ui.iq_analysis import LEGEND_LINE, label_parts, legend_head, own_place, shared_and_own

# Characters, size of the letters, space between entries, and columns, from what is easiest to read to what needs least
# room. The characters are those of a line, or with Hold those of a name.
_LOOKS = ((15, "small", .5, 1), (15, "small", .2, 1), (30, "small", .2, 1), (15, 6.5, .2, 1), (15, 6.5, .2, 2))
_HOLD_LOOKS = ((30, "small", .2, 1), (30, 6.5, .2, 1), (20, 6.5, .2, 1), (20, 6.5, .2, 2), (14, 6.5, .2, 2),
               (14, 5., .1, 2), (14, 5., .1, 3))


def _cut(curve):
    """The label of the cut that a curve shows, what it shows of it, and the name of the dataset subtracted from it."""
    return getattr(curve, "_grim_cut", (curve.get_label().strip(), None, None))


def _sources(axes):
    return tuple(dict.fromkeys(_cut(curve)[0] for curve in axes.get_legend_handles_labels()[0]))


def _subtracted(axes):
    return tuple(dict.fromkeys(filter(None, (_cut(curve)[2] for curve in axes.get_legend_handles_labels()[0]))))


def _datasets_and_places(sources, characters):
    """What the names of the datasets have in common, and the dataset and the place of each cut, where they differ."""
    names, *columns = zip(*map(label_parts, sources))
    columns = [column for column in columns if len(set(column)) > 1]
    places = [" | ".join(texts) for texts in zip(*columns)] if columns else [""] * len(names)
    datasets = tuple(dict.fromkeys(names))
    if len(datasets) == 1:
        return [], [("", place) for place in places]
    if columns:     # The place is not shortened.
        characters = max(14, characters - 3 - max(map(len, places)))
    shared, own = shared_and_own(datasets, characters)
    return shared, [(own[datasets.index(name)], place) for name, place in zip(names, places)]


class PanelLegendsLayout(ConstrainedLayoutEngine):
    """Keeps the legend of each panel beside it. One that the user dragged stays where it is.

    ``finish(legend, axes)`` gives a new legend the colors of the window.
    """

    def __init__(self, finish):
        super().__init__()
        self._finish = finish

    def execute(self, figure):
        renderer, gap, (full, height) = figure._get_renderer(), .06 * figure.dpi, figure.bbox.size
        panels = [axes for axes in figure.axes if axes.get_legend() is not None and axes.get_legend().get_visible()]
        own = [axes for axes in panels if own_place(axes.get_legend(), getattr(axes.get_legend(), "_grim_place", None))]
        size = tuple(figure.get_size_inches())
        if any(getattr(axes.get_legend(), "_grim_size", None) != size for axes in own):
            self._arrange(figure, 0.)     # The panels are as high as this whatever is beside them.
            tops = [axes.get_window_extent(renderer).y1 for axes in own]
            strains, held = {}, any(len(_sources(axes)) > 1 or len(_subtracted(axes)) > 1 for axes in own)
            for look in _HOLD_LOOKS if held else _LOOKS:
                self._make(own, look)
                boxes = [axes.get_legend().get_window_extent(renderer) for axes in own]
                widest = max(box.width for box in boxes)
                if widest <= .45 * full and all(
                        box.height <= top - low - .5 * gap for box, top, low in zip(boxes, tops, [*tops[1:], 0.])):
                    break
                # One below the other: what would cover something counts first, and then how narrow the plot gets.
                strains[look] = (max(1., sum(box.height + gap for box in boxes) / tops[0], (widest + 2. * gap) / (.6 * full)),
                                 max(1., widest / (.45 * full)))
            else:
                self._make(own, min(strains, key=strains.get))
            for axes in own:
                axes.get_legend()._grim_size = size
        widest = max((axes.get_legend().get_window_extent(renderer).width for axes in panels), default=0.)
        self._arrange(figure, min(.6, (widest + 2. * gap) / full) if panels else 0.)
        right = max((axes.get_tightbbox(renderer, for_layout_only=True).x1 for axes in figure.axes), default=0.)
        left = max(0., min(right + gap, full - gap - widest))
        talls, bottoms, free = [axes.get_legend().get_window_extent(renderer).height for axes in own], [], height
        for axes, tall in zip(own, talls):     # From the top of its panel, or below the one before it, ...
            bottoms.append(min(axes.get_window_extent(renderer).y1, free) - tall)
            free = bottoms[-1] - .5 * gap
        free = gap
        for number, tall in reversed(list(enumerate(talls))):     # ... but higher if there is no room below.
            bottoms[number] = max(bottoms[number], min(free, height - gap - tall))
            free = bottoms[number] + tall + .5 * gap
        for axes, bottom in zip(own, bottoms):
            legend, plot = axes.get_legend(), axes.get_window_extent(renderer)
            legend._grim_place = (left - plot.x0) / plot.width, (bottom - plot.y0) / plot.height
            legend.set_loc(legend._grim_place)

    def _arrange(self, figure, room):
        for axes in figure.axes:
            if axes.get_legend() is not None:
                axes.get_legend().set_in_layout(False)
        self.set(rect=(0., 0., 1. - room, 1.))
        super().execute(figure)

    def _make(self, panels, look):
        """New legends. With Hold each entry names its dataset, and the head what long names have in common."""
        characters, size, spacing, columns = look
        for number, axes in enumerate(panels):
            curves, sources = axes.get_legend_handles_labels()[0], _sources(axes)
            # The title of the plot names a single one, and where it was measured.
            subtracted = _subtracted(axes)
            also_shared, minus = shared_and_own(subtracted, characters) if len(subtracted) > 1 else ([], None)
            shared, names = ((_datasets_and_places if minus else shared_and_own)(sources, characters)
                             if len(sources) > 1 else ([], None))
            shared = [text for text in dict.fromkeys((*shared, *also_shared)) if "…" in text]
            texts = []
            for curve in curves:
                source, label, other = _cut(curve)
                if getattr(axes, "_grim_legend_from", 1) > 1:     # One curve for each cut. The axis says what it shows.
                    label = None
                name = names and names[sources.index(source)]
                if minus:     # The title names a single one.
                    dataset, place = name or ("", "")
                    name = f"{dataset} minus {minus[subtracted.index(other)]}".strip() + (place and f" | {place}")
                text = " · ".join(filter(None, (name, label)))
                curve._grim_legend_text = "\n".join(textwrap.wrap(
                    text or source, characters if names is None and minus is None else LEGEND_LINE + 5))
                texts.append(curve._grim_legend_text)
            options = axes._grim_legend_options = dict(fontsize=size, labelspacing=spacing, ncols=columns)
            if shared and not number:
                options.update(title=legend_head(shared), title_fontsize=size, alignment="left")
            self._finish(axes.legend(curves, texts, **options), axes)
