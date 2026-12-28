"""Small shared adapters from engineering controls to pure analysis results."""
import math

from matplotlib import rcParams

from GRIM_Backend.plotting.analysis_results import (
    AnalysisOptions,
)


def _curves(axes):
    """Without the markers that the user has set on them."""
    return axes.get_legend_handles_labels()[0]


def _cut_colors(axes, cut_key):
    """The color of a cut, and the next one, so that the curves in ``axes``, one for each held cut, differ."""
    colors = rcParams["axes.prop_cycle"].by_key()["color"]
    # Without the colors that the user gave to datasets, and without a curve that is drawn again.
    used = [getattr(line, "_grim_base_style", {}).get("color", line.get_color()) for line in _curves(axes)
            if getattr(line, "_grim_cut_key", None) != cut_key]
    # Every other one first, so that the next one is free, too.
    numbers = [*range(0, len(colors), 2), *range(1, len(colors), 2)]
    number = next((number for number in numbers if colors[number] not in used), numbers[len(used) % len(numbers)])
    return colors[number], colors[(number + 1) % len(colors)]


def render_analysis_result(result, figure, display_line, cut_key=()):
    figure.clear()
    axes = ([figure.add_subplot(111)] if len(result.axes) == 1 else
            list(figure.subplots(len(result.axes), 1, sharex=result.share_x)))
    # The panel with the fewest curves has one for each held cut.
    colors = _cut_colors(min(axes, key=lambda axis: len(_curves(axis))), cut_key)
    for trace in result.traces:
        style = {} if trace.cut_color is None else {"color": colors[trace.cut_color]}
        line = display_line(axes[trace.panel], trace.x, trace.y, label=trace.label,
                            runs=trace.runs, split_gaps=trace.split_gaps, **style, **trace.style)
        if line is not None:
            line._grim_title = result.axes[trace.panel].get("title")
    for axis, specification in zip(axes, result.axes):
        options = dict(specification)
        legend, grid = options.pop("legend", math.inf), options.pop("grid", False)
        if "title" in options and _curves(axis):     # Of the last one that can be seen.
            options["title"] = getattr(_curves(axis)[-1], "_grim_title", None) or options["title"]
        axis.set(**options)
        axis._grim_legend_from = legend     # The Legend button shows the same ones again.
        if len(axis.get_legend_handles_labels()[0]) >= legend:
            axis.legend()
        if grid:
            axis.grid(True, alpha=.25)
    if result.equal_aspect:
        axes[0].set_aspect("equal", adjustable="datalim")
    return axes


class EngineeringAnalysisPresenter:
    """Both GUI presentations capture the same explicit numerical inputs."""
    def _analysis_options(self):
        return AnalysisOptions(self.floor.value(), self._maximum_gap(),
                               self._region(), self.phase_sign.currentData())

    def _publish_analysis(self, key, result):
        figure, canvas, table, note = self._panels[key]
        render_analysis_result(result, figure, self._display_line, self._cut_key())
        table.populate(result.rows)
        note.setText(" ".join(result.notes))
        self._samples[key] = result.samples
        canvas.draw_idle()
