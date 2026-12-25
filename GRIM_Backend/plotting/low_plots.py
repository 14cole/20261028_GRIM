"""Labels that fit a plot in a low window."""
from __future__ import annotations

from matplotlib import rcParams
from matplotlib.textpath import text_to_path


def fit_labels(figure) -> None:
    """Shorten y labels to the height of the figure; in a high one they are as the plot set them."""
    height = 72.0 * float(figure.get_figheight())  # points, as letters, so for every screen scaling
    pair = getattr(figure, "_grim_compare_axes", ())
    if pair and all(axes in figure.axes for axes in pair):
        _fit_compare(*pair, low=height < 230.0)
    for axes in figure.axes:
        label = axes.yaxis.label
        text, size = label.get_text(), label.get_fontsize()
        if not text.strip():
            continue
        normal, fitted = getattr(label, "_grim_sizes", (size, size))
        if size != fitted:  # The plot has set another one since.
            normal = size
        length = normal / size * max(
            text_to_path.get_text_width_height_descent(line, label.get_fontproperties(), ismath="$" in line)[0]
            for line in text.split("\n"))
        # It is centered on the axes, which the numbers and the label below them push up by half their height.
        fitted = min(normal, normal * max(height - 32.0, 1.0) / length)
        if fitted != size:
            label.set_fontsize(fitted)
        label._grim_sizes = normal, fitted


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
