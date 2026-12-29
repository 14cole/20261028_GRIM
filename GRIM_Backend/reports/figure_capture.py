"""Copy the plot or ISAR image drawn in the Plotting tab onto a report slide.

The live figure is redrawn once at slide size with report colors and then put
back exactly as it was: size, layout, axis limits, and every recolored artist.
"""
from __future__ import annotations

import io
from contextlib import contextmanager

from matplotlib.backends.backend_agg import RendererAgg

from GRIM_Backend.plotting.low_plots import fit_labels, has_panels, own_sizes
from GRIM_Backend.plotting.registry import PLOT_MODES
from GRIM_Backend.reports.report import (
    POINTS_PER_INCH, PlotRenderStyle, PlotSpec, frequency_single_geometry,
)

# The Plotting tab keeps one canvas for ordinary plots and one for ISAR.
_CANVASES = ("plotting", "isar")
_LABELS = {"isar_image": "ISAR image", "isar_composite": "ISAR composite"}
_DPI = 200


class PlotFigureSource:
    """Offer the main window's drawn figures to the PPT tab."""

    def __init__(self, window):
        self._window = window

    def choices(self):
        """Return ``(canvas key, menu label)`` for every canvas with a plot."""
        return tuple(
            (key, _mode_label(context.last_plot_mode)
             + ("" if _shows_last_plot(context) else " (not drawn)"))
            for key in _CANVASES
            if (context := self._window._plot_contexts.get(key)) is not None
            and _has_plot(context)
        )

    def capture(self, key):
        """Return one canvas as ``(plot name, slide-ready figure)``."""
        window, context = self._window, self._window._plot_contexts[key]
        if not _has_plot(context):
            raise ValueError("That canvas has no plot. Draw one first.")
        mode = str(context.last_plot_mode)
        if mode.startswith("isar_") and getattr(window, "_isar_busy", False):
            raise ValueError("The ISAR image is still being computed. Wait for it to finish.")
        if not _shows_last_plot(context):
            raise ValueError(
                f"The last plot chosen, {_mode_label(mode)}, was not drawn, so the canvas "
                "still shows an older plot. Draw it in the Plotting tab first.")
        if mode.startswith("isar_"):
            if (getattr(window, "_last_isar_completed_view_revision", None)
                    != getattr(window, "_isar_view_revision", 0)
                    or getattr(window, "_last_isar_figure_token", None) is not context.plot_figure):
                raise ValueError("The ISAR settings changed after the image was drawn. Redraw it first.")
        label = _mode_label(mode)
        caption = _figure_caption(context.plot_figure)
        return label, PlotSpec(
            plot_id=f"figure_{key}_{mode}", kind="figure",
            title=f"{label} | {caption}" if caption else label,
            x_label="", y_label="", series=(), show_legend=False,
            image_png=_render(context, window.application_palette),
        )

    def datasets(self, key):
        """Return ``(row ID, name, weak reference to the data)`` of what a canvas shows, as it was drawn.

        Each curve and image, or its axes, knows its datasets, also after Hold and removed curves.
        """
        return tuple(
            mark for axes in self._window._plot_contexts[key].plot_figure.axes
            for artist in (axes, *axes.lines, *axes.collections, *axes.images)
            for mark in getattr(artist, "_grim_datasets", ()))


def _mode_label(mode):
    known = PLOT_MODES.get(str(mode))
    return _LABELS.get(str(mode)) or (
        known.label if known else str(mode).replace("_", " ").capitalize())


def _shows_last_plot(context):
    """Return whether the canvas shows the plot of the last click.

    A click changes ``last_plot_mode`` and counts up the generation, so both can
    belong to a plot that was refused or canceled while an older picture stays,
    also one of the same type. The plot recipe and the generation of the figure
    follow only once a plot is drawn. Phase, polarization, and measurement plots
    clear the recipe and mark their axes instead. Curves that Hold keeps stay
    when such an analysis is unavailable, and the line above them says so.
    """
    mode, spec = str(context.last_plot_mode), context.last_python_plot_spec
    if spec:
        return (mode == (spec[3] if spec[0] == "supported" else spec[1])
                and getattr(context.plot_figure, "_grim_drawn_generation", None)
                == context.session.state.get("_plot_render_generation"))
    if mode in ("engineering_phase", "engineering_polarization") and context.inline_analysis is not None \
            and context.inline_analysis.summary.property("unavailable"):
        return False
    return mode.startswith("engineering_") and any(
        getattr(axes, "_grim_engineering_axis", False) for axes in context.plot_figure.axes)


def _has_plot(context):
    return context.last_plot_mode is not None and any(
        axes.has_data() for axes in context.plot_figure.axes)


def _figure_caption(figure):
    title = getattr(figure, "_suptitle", None)
    texts = [title.get_text() if title is not None else ""]
    texts += [axes.get_title() for axes in figure.axes]
    first = next((text for text in texts if text.strip()), "")
    # Later lines hold details that stay readable on the figure itself.
    return " ".join(first.strip().split("\n")[0].split())


def _render(context, palette):
    frame = frequency_single_geometry().plot_frames[0]
    figure = context.plot_figure
    size, dpi = figure.get_size_inches().copy(), figure.dpi
    # Equal-aspect axes may adjust their data limits to a new canvas shape.
    limits = [
        (axes, name, getattr(axes, f"get_{name}lim")(), getattr(axes, f"get_autoscale{name}_on")())
        for axes in figure.axes for name in ("x", "y", "z") if hasattr(axes, f"get_{name}lim")
    ]
    # Layout engines start from the positions left by the previous draw.
    margins = {name: getattr(figure.subplotpars, name)
               for name in ("left", "right", "bottom", "top", "wspace", "hspace")}
    positions = [(axes, axes.get_position(original=True).frozen(), axes.get_position().frozen())
                 for axes in figure.axes]
    output = io.BytesIO()
    # Canvas observers must not react to this temporary size and color.
    with figure.canvas.callbacks.blocked(signal="draw_event"):
        try:
            figure.set_size_inches(
                frame.width / POINTS_PER_INCH, frame.height / POINTS_PER_INCH, forward=False)
            panels = has_panels(figure)
            if panels:
                own_sizes(figure)
                # Numbers can be more at the resolution of the picture, and those were not recolored.
                figure.set_dpi(_DPI)
            # Create this size's tick labels first so they are recolored too.
            figure.draw_without_rendering()
            # Long labels and titles have the letters that fit the window.
            for _ in range(8):
                if not fit_labels(figure, RendererAgg(1, 1, _DPI)) or not panels:
                    break
                figure.draw_without_rendering()
            with _report_colors(context, palette):
                figure.savefig(output, format="png", dpi=_DPI,
                               facecolor=figure.get_facecolor(), edgecolor="none")
        finally:
            figure.set_dpi(dpi)
            figure.set_size_inches(*size, forward=False)
            for axes, name, values, automatic in limits:
                if tuple(getattr(axes, f"get_{name}lim")()) != tuple(values):
                    getattr(axes, f"set_{name}lim")(values, emit=False, auto=automatic)
            figure.subplotpars.update(**margins)
            for axes, original, active in positions:
                # set_position() would also take the axes out of the layout.
                axes._set_position(original, which="original")
                axes._set_position(active, which="active")
            context.plot_canvas.draw_idle()
    return output.getvalue()


@contextmanager
def _report_colors(context, palette):
    """Show application-palette colors as report colors while saving.

    A plot background the user picked is a deliberate look, so that figure
    keeps all of its colors.
    """
    if context.plot_bg_color:
        yield
        return
    from matplotlib.colors import to_rgba

    style = PlotRenderStyle()

    def rgb(color):
        return tuple(round(channel * 255) for channel in to_rgba(color)[:3])

    mapping = {
        rgb(source): to_rgba(target)[:3]
        for source, target in (
            (palette["border"], style.axes_edge),
            (context.plot_grid_color or palette["grid"], style.grid),
            (context.plot_text_color or palette["text"], style.text),
            (palette["panel_bg"], style.background),
        )
    }

    def report_color(color):
        try:
            red, green, blue, alpha = to_rgba(color)
        except (TypeError, ValueError):
            return None  # "auto", "face", and color arrays follow other colors.
        target = mapping.get(rgb((red, green, blue)))
        return None if target is None or alpha == 0 else (*target, alpha)

    undo = []
    try:
        for artist in _artists(context.plot_figure):
            for name in ("color", "markeredgecolor", "markerfacecolor", "facecolor", "edgecolor"):
                getter = getattr(artist, f"get_{name}", None)
                setter = getattr(artist, f"set_{name}", None)
                if getter is None or setter is None:
                    continue
                current = getter()
                replacement = report_color(current)
                # Markers normally follow their line; pinning them would stick.
                if replacement is None or (
                        name.startswith("marker") and _same(current, artist.get_color())):
                    continue
                undo.append((setter, current))
                setter(replacement)
        yield
    finally:
        for setter, color in reversed(undo):
            setter(color)


def _same(left, right):
    from matplotlib.colors import same_color
    try:
        return same_color(left, right)
    except (TypeError, ValueError):
        return False


def _artists(figure):
    """Yield artists that hold one color each, including text boxes."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Text

    for artist in figure.findobj(lambda item: isinstance(item, (Line2D, Patch, Text))):
        yield artist
        for extra in (getattr(artist, "arrow_patch", None),
                      artist.get_bbox_patch() if isinstance(artist, Text) else None):
            if extra is not None:
                yield extra
