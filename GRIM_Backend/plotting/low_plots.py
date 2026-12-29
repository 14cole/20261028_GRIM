"""Labels, titles and rows of panels that fit a small window."""
from __future__ import annotations

import math
import textwrap

from matplotlib import rcParams


def panel_title(name, details, width=28) -> str:
    """A dataset name and details in lines that fit one of several panels; a very long name keeps its beginning and end."""
    name = str(name)
    if len(name) > 3 * width:
        name = f"{name[:40]}…{name[-40:]}"
    lines = textwrap.wrap(name, width) or [name]
    for number, detail in enumerate(details):
        if number and len(lines[-1]) + 3 + len(detail) <= width:
            lines[-1] += f" | {detail}"
        else:
            lines.append(detail)
    return "\n".join(lines)


def colorbar_gap(axes) -> dict:
    """More room before the colorbar of several panels with dataset names, which can be wider than they are."""
    return {"pad": 0.08} if len(axes) > 1 and hasattr(axes[0], "_grim_panel_name") else {}


def need_height(figure, panels, height, *, beside=False) -> None:
    """Of several panels, in up to three columns, each row gets at least ``height``, and their labels stay apart.

    So do those of one panel that has a plot ``beside`` it.
    """
    rows = math.ceil(len(panels) / min(3, math.ceil(math.sqrt(len(panels)))))
    figure._grim_panels = panels[0] if len(panels) > 1 or beside else None, height * rows


def has_panels(figure) -> bool:
    """Whether the plot has asked for the height of its panels."""
    return getattr(figure, "_grim_panels", (None, 0))[0] in figure.axes


def lowest_height(figure) -> int:
    """What the plot needs at least; where a window has less it scrolls."""
    return max(200, figure._grim_panels[1]) if has_panels(figure) else 200


def own_sizes(figure) -> None:
    """Give titles and labels the size that the plot has set."""
    for axes in figure.axes:
        for text in (axes.title, axes.xaxis.label, axes.yaxis.label):
            text.set_fontsize(_normal_size(text))


def fit_labels(figure, renderer) -> bool:
    """Shorten y labels to the height of the figure and titles to its width; with room enough they are as the plot set them.

    Whether one got another size. The layout moves what they have to fit, so ask again after it.
    """
    size = 72.0 * figure.get_size_inches()  # points, as letters, so for every screen scaling
    width, height = float(size[0]), float(size[1])
    pair = getattr(figure, "_grim_compare_axes", ())
    if pair and all(axes in figure.axes for axes in pair):
        _fit_compare(*pair, low=height < 230.0)
    titles = [axes.title for axes in figure.axes] + ([] if figure._suptitle is None else [figure._suptitle])
    texts = titles + [label for axes in figure.axes for label in (axes.xaxis.label, axes.yaxis.label)]
    before = [text.get_fontsize() for text in texts]
    rows, grow = lowest_height(figure) > 200, True
    if has_panels(figure):
        # Panels move with the size of their titles. These could grow and shrink in turn forever,
        # so they only grow in the first rounds after a new plot or size.
        shown, (last, rounds) = [*figure.bbox.size, *figure.axes], getattr(figure, "_grim_fits", (None, 0))
        figure._grim_fits = shown, rounds + 1 if shown == last else 1
        grow = figure._grim_fits[1] <= 3
    for axes in figure.axes:
        # It is centered on the axes, which the numbers and the label below them push up by half their height.
        # Above and below it are titles where panels stand in rows.
        room = height * axes.get_position().height + 4.0 if rows else height - 32.0
        _fit(axes.yaxis.label, "height", room, renderer, 6.0 if rows else 4.0, grow)
    stacked = getattr(figure, "_grim_stacked", ())
    if len(stacked) > 1 and all(axes in figure.axes for axes in stacked):
        _fit_stacked([axes.yaxis.label for axes in stacked if axes.get_ylabel().strip()], renderer)
    for title in titles:
        middle = title.get_position()[0] if title is figure._suptitle else sum(title.axes.get_position().intervalx) / 2.0
        if title is figure._suptitle or not has_panels(figure):
            _fit(title, "width", width * 2.0 * min(middle, 1.0 - middle) - 6.0, renderer)
    for axes in () if rows else figure.axes:
        _keep_below_title(axes, renderer)
    if has_panels(figure):
        plots = [(axes, axes.bbox) for axes in figure.axes]
        plots += [(None, axes.yaxis.label.get_window_extent(renderer)) for axes in figure.axes if axes.get_ylabel().strip()]
        for row in ([axes.title for axes in figure.axes], [axes.xaxis.label for axes in figure.axes]):
            _fit_row([text for text in row if text.get_text().strip()], plots, float(figure.bbox.width), renderer, grow)
    return any(abs(text.get_fontsize() - size) > 0.1 for text, size in zip(texts, before))


def _keep_below_title(axes, renderer) -> None:
    """Make a y label smaller if a title that is wider than the plot, as beside a legend, reaches over its upper end."""
    title, label = axes.title, axes.yaxis.label
    if title.get_text().strip() and label.get_text().strip():
        above, box, points = title.get_window_extent(renderer), label.get_window_extent(renderer), renderer.points_to_pixels
        if above.padded(points(4.0), points(2.0)).overlaps(box):     # The layout still moves them a little.
            _fit(label, "height", (2.0 * above.y0 - box.y0 - box.y1) * 72.0 / renderer.dpi - 4.0, renderer, grow=False)


def _fit_stacked(labels, renderer) -> None:
    """Make y labels of panels above each other smaller, all alike, until they stay apart."""
    gap = renderer.points_to_pixels(6.0)
    while len(labels) > 1 and min(label.get_fontsize() for label in labels) > 4.0:
        boxes = [label.get_window_extent(renderer) for label in labels]
        needed = max(((upper.height + lower.height) / 2.0 + gap) / max(abs(upper.y0 + upper.y1 - lower.y0 - lower.y1) / 2.0, 1.0)
                     for upper, lower in zip(boxes, boxes[1:]))
        if needed <= 1.0:
            break
        for label in labels:
            normal = _normal_size(label)
            label.set_fontsize(max(label.get_fontsize() / max(needed, 1.01), 4.0))
            label._grim_sizes = normal, label.get_fontsize()


def _fit_row(texts, plots, width, renderer, grow) -> None:
    """Make texts smaller, all alike so that panels do not differ, until none reaches another, a plot, or the edge."""
    normals, gap = [_normal_size(text) for text in texts], renderer.points_to_pixels(3.0)
    scale = 1.0 if grow else min((text.get_fontsize() / normal for text, normal in zip(texts, normals)), default=1.0)
    while True:
        for text, normal in zip(texts, normals):
            text.set_fontsize(normal * scale)
            text._grim_sizes = normal, normal * scale
        boxes = [text.get_window_extent(renderer) for text in texts]
        needed = max((_times_too_long(box, boxes[:number], [other for axes, other in plots if axes is not text.axes],
                                      width, gap) for number, (text, box) in enumerate(zip(texts, boxes))), default=0.0)
        if needed <= 1.0 or scale <= 0.4:
            return
        scale = max(scale / max(needed, 1.01), 0.4)


def _times_too_long(box, texts, plots, width, gap) -> float:
    middle, half = (box.x0 + box.x1) / 2.0, box.width / 2.0
    needed = half / max(min(middle, width - middle) - gap, 1.0)
    for other in plots:  # The tail of a y or q touches the plots below, by less than a point.
        if min(box.y1, other.y1) - max(box.y0, other.y0) > gap / 3.0 and not other.x0 <= middle <= other.x1:
            needed = max(needed, half / max(max(other.x0 - middle, middle - other.x1) - gap, 1.0))
    for other in texts:  # Both get smaller.
        if other.y0 < box.y1 and box.y0 < other.y1:
            apart = abs(middle - (other.x0 + other.x1) / 2.0)
            needed = max(needed, (half + other.width / 2.0) / max(apart - gap, 1.0))
    return needed


def _normal_size(text) -> float:
    """The size that the plot has set, last or before it was fitted."""
    size = text.get_fontsize()
    normal, fitted = getattr(text, "_grim_sizes", (size, size))
    return normal if size == fitted else size


def _fit(text, side, room, renderer, least=4.0, grow=True) -> None:
    """Give a text smaller letters if its ``side`` is longer than ``room`` points, and its own ones if not."""
    normal = _normal_size(text)
    text.set_fontsize(fitted := normal if grow else text.get_fontsize())
    # Measured as it is drawn: small letters are fitted to the pixels, up to a tenth wider than their outlines.
    while fitted > least and (length := getattr(text.get_window_extent(renderer), side) * 72.0 / renderer.dpi) > room:
        text.set_fontsize(fitted := max(fitted * min(room / length, 0.99), least))
    text._grim_sizes = normal, fitted


def _fit_compare(top, residual, *, low) -> None:
    """The y labels of the two plots would run into each other."""
    if low == getattr(residual, "_grim_low", False):
        return
    residual._grim_low = low
    for axes, normal in ((top, rcParams["axes.labelsize"]), (residual, 8)):
        axes.yaxis.label.set_fontsize(8 if low else normal)
        axes.tick_params(axis="y", labelsize=7 if low else rcParams["ytick.labelsize"])
    label, words = residual.yaxis.label, ("Difference ", "Diff.\n")
    label.set_text(label.get_text().replace(words[not low], words[low]))
