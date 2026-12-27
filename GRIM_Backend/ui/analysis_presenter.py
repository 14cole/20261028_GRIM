"""Small shared adapters from engineering controls to pure analysis results."""
from GRIM_Backend.plotting.analysis_results import (
    AnalysisOptions,
)


def render_analysis_result(result, figure, display_line):
    figure.clear()
    axes = ([figure.add_subplot(111)] if len(result.axes) == 1 else
            list(figure.subplots(len(result.axes), 1, sharex=result.share_x)))
    for trace in result.traces:
        display_line(axes[trace.panel], trace.x, trace.y, label=trace.label,
                     runs=trace.runs, split_gaps=trace.split_gaps, **trace.style)
    for axis, specification in zip(axes, result.axes):
        options = dict(specification)
        legend, grid = options.pop("legend", False), options.pop("grid", False)
        axis.set(**options)
        axis._grim_shows_legend = legend     # The Legend button shows the same ones again.
        if legend and axis.lines:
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
        render_analysis_result(result, figure, self._display_line)
        table.populate(result.rows)
        note.setText(" ".join(result.notes))
        self._samples[key] = result.samples
        canvas.draw_idle()
