"""Deterministic GRIM plot reports for Microsoft PowerPoint.

The planning and PNG-rendering portions of this module are deliberately free
of Qt and PowerPoint.  They can therefore drive both the GRIM slide preview
and ordinary unit tests.  Only :class:`PowerPointComBridge` knows about
Windows COM automation.

Live export attaches to desktop PowerPoint when it is already running or starts
it when needed.  It closes only the temporary report presentation it creates.
``pywin32`` remains an optional, Windows-only runtime dependency.
"""

from __future__ import annotations

import io
import math
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager, suppress
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Literal, Mapping, Protocol, Sequence

from GRIM_Backend.plotting.plain_names import plain_names
# pywin32 is intentionally optional outside live Windows export.
from GRIM_Backend.reports.powerpoint import pythoncom, pywin32_problem, win32com


POINTS_PER_INCH = 72.0
SLIDE_WIDTH_POINTS = 13.3333333333 * POINTS_PER_INCH
SLIDE_HEIGHT_POINTS = 7.5 * POINTS_PER_INCH
SLIDE_TITLE_FONT_SIZE_POINTS = 21.0
SLIDE_FOOTER_FONT_SIZE_POINTS = 8.5
MASTER_LEGEND_IMAGE_INDEX = -1

PP_LAYOUT_BLANK = 12
PP_SAVE_AS_OPEN_XML_PRESENTATION = 24
MSO_BRING_TO_FRONT = 0
MSO_FALSE = 0
MSO_TRUE = -1
MSO_TEXT_ORIENTATION_HORIZONTAL = 1
PP_ALIGN_LEFT = 1
PP_ALIGN_CENTER = 2
PP_ALIGN_RIGHT = 3
PP_AUTO_SIZE_NONE = 0
PP_AUTO_SIZE_SHAPE_TO_FIT_TEXT = 1
MSO_ANCHOR_TOP = 1
MSO_ANCHOR_MIDDLE = 3
MSO_ANCHOR_BOTTOM = 4
DEFAULT_AZIMUTH_TEMPLATE_LAYOUT = "GRIM Azimuth 3x2"
DEFAULT_FREQUENCY_TEMPLATE_LAYOUT = "GRIM Frequency Sweep"

PlotKind = Literal["azimuth_rect", "azimuth_polar", "elevation", "frequency", "cdf", "exceedance", "sector_stats", "figure"]
LayoutKind = Literal["azimuth_3x2", "frequency_single"]
RenderedImageKey = tuple[int, int]
TemplateLayoutNames = Mapping[LayoutKind, str]


@dataclass(frozen=True)
class Rect:
    """A rectangle in PowerPoint points on the canonical 16:9 slide."""

    left: float
    top: float
    width: float
    height: float

    def __post_init__(self) -> None:
        values = (self.left, self.top, self.width, self.height)
        if not all(math.isfinite(float(value)) for value in values):
            raise ValueError("Slide geometry must contain only finite values.")
        if self.left < 0 or self.top < 0:
            raise ValueError("Slide geometry cannot start outside the slide.")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Slide geometry width and height must be positive.")

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def bottom(self) -> float:
        return self.top + self.height

    def scaled(self, x_scale: float, y_scale: float) -> "Rect":
        return Rect(
            left=self.left * x_scale,
            top=self.top * y_scale,
            width=self.width * x_scale,
            height=self.height * y_scale,
        )


@dataclass(frozen=True)
class SlideGeometry:
    """Fixed title, plot, and footer geometry for one layout family."""

    width: float
    height: float
    title: Rect
    master_legend: Rect
    footer: Rect
    page_number: Rect
    plot_frames: tuple[Rect, ...]

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Slide dimensions must be positive.")
        for box in (
            self.title,
            self.master_legend,
            self.footer,
            self.page_number,
            *self.plot_frames,
        ):
            if box.right > self.width + 1e-6 or box.bottom > self.height + 1e-6:
                raise ValueError("A slide element extends beyond the slide canvas.")

    def scaled_to(self, width: float, height: float) -> "SlideGeometry":
        """Scale canonical positions to the presentation's actual page size."""

        if width <= 0 or height <= 0:
            raise ValueError("PowerPoint returned invalid slide dimensions.")
        x_scale = width / self.width
        y_scale = height / self.height
        return SlideGeometry(
            width=float(width),
            height=float(height),
            title=self.title.scaled(x_scale, y_scale),
            master_legend=self.master_legend.scaled(x_scale, y_scale),
            footer=self.footer.scaled(x_scale, y_scale),
            page_number=self.page_number.scaled(x_scale, y_scale),
            plot_frames=tuple(
                frame.scaled(x_scale, y_scale) for frame in self.plot_frames
            ),
        )


def azimuth_3x2_geometry() -> SlideGeometry:
    """Return the canonical row-major 3-column by 2-row plot layout."""

    slide_w = SLIDE_WIDTH_POINTS
    slide_h = SLIDE_HEIGHT_POINTS
    margin_x = 0.47 * POINTS_PER_INCH
    column_gap = 12.0
    row_gap = 10.0
    plot_top = 1.09 * POINTS_PER_INCH
    plot_bottom = 503.0
    plot_width = (slide_w - 2.0 * margin_x - 2.0 * column_gap) / 3.0
    plot_height = (plot_bottom - plot_top - row_gap) / 2.0
    frames = tuple(
        Rect(
            margin_x + column * (plot_width + column_gap),
            plot_top + row * (plot_height + row_gap),
            plot_width,
            plot_height,
        )
        for row in range(2)
        for column in range(3)
    )
    return SlideGeometry(
        width=slide_w,
        height=slide_h,
        title=Rect(
            0.76 * POINTS_PER_INCH,
            0.42 * POINTS_PER_INCH,
            11.82 * POINTS_PER_INCH,
            0.36 * POINTS_PER_INCH,
        ),
        master_legend=Rect(
            0.76 * POINTS_PER_INCH,
            1.05 * POINTS_PER_INCH,
            11.82 * POINTS_PER_INCH,
            0.22 * POINTS_PER_INCH,
        ),
        footer=Rect(34.0, 514.0, slide_w - 150.0, 15.0),
        page_number=Rect(slide_w - 105.0, 514.0, 71.0, 15.0),
        plot_frames=frames,
    )


def frequency_single_geometry() -> SlideGeometry:
    """Return the canonical single-frequency-sweep layout."""

    slide_w = SLIDE_WIDTH_POINTS
    slide_h = SLIDE_HEIGHT_POINTS
    return SlideGeometry(
        width=slide_w,
        height=slide_h,
        title=Rect(
            0.76 * POINTS_PER_INCH,
            0.42 * POINTS_PER_INCH,
            11.82 * POINTS_PER_INCH,
            0.36 * POINTS_PER_INCH,
        ),
        master_legend=Rect(
            0.76 * POINTS_PER_INCH,
            1.05 * POINTS_PER_INCH,
            11.82 * POINTS_PER_INCH,
            0.22 * POINTS_PER_INCH,
        ),
        footer=Rect(42.0, 514.0, slide_w - 158.0, 15.0),
        page_number=Rect(slide_w - 105.0, 514.0, 63.0, 15.0),
        plot_frames=(
            Rect(
                54.0,
                1.09 * POINTS_PER_INCH,
                slide_w - 108.0,
                499.0 - 1.09 * POINTS_PER_INCH,
            ),
        ),
    )


def geometry_for_layout(layout: LayoutKind) -> SlideGeometry:
    if layout == "azimuth_3x2":
        return azimuth_3x2_geometry()
    if layout == "frequency_single":
        return frequency_single_geometry()
    raise ValueError(f"Unsupported slide layout: {layout!r}")


def _multi_plot_axes_top(plot: "PlotSpec", height_points: float) -> float:
    """Top of the axes that keeps a small panel's title below the slide legend.

    The slide legend intentionally overlaps the top of the first plot row. A
    two-line title, or a polar title raised by its 0 degree tick label, needs
    more headroom than an ordinary one-line title to stay clear of it.
    """

    geometry = azimuth_3x2_geometry()
    overlap = geometry.master_legend.bottom - geometry.plot_frames[0].top
    needed = overlap + 2.0 + 11.5 * (plot.title.count("\n") + 1) + 5.0
    if plot.kind == "azimuth_polar":
        needed += 13.0
    default = 0.82 if plot.kind == "azimuth_polar" else 0.84
    return max(0.5, min(default, 1.0 - needed / height_points))


@dataclass(frozen=True)
class PlotSeries:
    """One line to render into an individual plot PNG."""

    x: tuple[float, ...]
    y: tuple[float, ...]
    label: str = ""
    color: str | None = None
    line_style: str = "-"
    line_width: float = 1.5
    draw_style: str = "default"
    # Samples behind a distribution curve, whose points are distinct levels.
    sample_count: int | None = None

    @classmethod
    def from_values(
        cls,
        x: Iterable[float],
        y: Iterable[float],
        *,
        label: str = "",
        color: str | None = None,
        line_style: str = "-",
        line_width: float = 1.5,
    ) -> "PlotSeries":
        return cls(
            x=tuple(float(value) for value in x),
            y=tuple(float(value) for value in y),
            label=str(label),
            color=color,
            line_style=str(line_style),
            line_width=float(line_width),
        )

    def __post_init__(self) -> None:
        if not self.x or len(self.x) != len(self.y):
            raise ValueError("Every plot series needs equally sized, non-empty x/y data.")
        if not all(math.isfinite(value) for value in self.x):
            raise ValueError("Plot x values must all be finite.")
        if any(value == math.inf for value in self.y):
            raise ValueError("Plot y values may contain finite values, zero-power -inf, or NaN gaps, not infinity above zero.")
        if not any(not math.isnan(value) for value in self.y):
            raise ValueError("Every plot series needs at least one finite y value or zero-power -inf score.")
        if self.line_width <= 0 or not math.isfinite(self.line_width):
            raise ValueError("Plot line width must be a positive finite number.")
        if self.draw_style not in {"default", "steps-pre", "steps-post"}:
            raise ValueError("Unsupported report line draw style.")


@dataclass(frozen=True)
class LegendEntry:
    """One series key in a slide-level legend."""

    label: str
    series_index: int
    color: str | None = None
    line_style: str = "-"
    line_width: float = 1.5

    def __post_init__(self) -> None:
        if not str(self.label).strip():
            raise ValueError("Master legend entries require non-empty labels.")
        if (
            isinstance(self.series_index, bool)
            or not isinstance(self.series_index, int)
            or self.series_index < 0
        ):
            raise ValueError("Master legend series indices must be non-negative integers.")
        if not math.isfinite(float(self.line_width)) or float(self.line_width) <= 0:
            raise ValueError("Master legend line widths must be positive and finite.")


@dataclass(frozen=True)
class PlotSpec:
    """A Qt-free description of one independently rendered plot."""

    plot_id: str
    kind: PlotKind
    title: str
    x_label: str
    y_label: str
    series: tuple[PlotSeries, ...]
    x_limits: tuple[float, float] | None = None
    y_limits: tuple[float, float] | None = None
    x_tick_step: float | None = None
    y_tick_step: float | None = None
    show_grid: bool = True
    show_legend: bool = True
    note: str = ""
    # A finished Plotting or ISAR canvas (kind "figure") instead of data series.
    image_png: bytes = field(default=b"", repr=False)

    def __post_init__(self) -> None:
        if not self.plot_id.strip():
            raise ValueError("Every plot needs a stable, non-empty plot_id.")
        if self.kind not in ("azimuth_rect", "azimuth_polar", "elevation", "frequency", "cdf", "exceedance", "sector_stats", "figure"):
            raise ValueError(f"Unsupported report plot kind: {self.kind!r}")
        if self.kind == "figure":
            if self.series or not self.image_png.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError(f"Figure {self.plot_id!r} needs one PNG image and no data series.")
        elif self.image_png:
            raise ValueError(f"Plot {self.plot_id!r} cannot hold both an image and data series.")
        elif not self.series:
            raise ValueError(f"Plot {self.plot_id!r} has no data series.")
        for name, limits in (("x", self.x_limits), ("y", self.y_limits)):
            if limits is None:
                continue
            low, high = (float(limits[0]), float(limits[1]))
            if not math.isfinite(low) or not math.isfinite(high) or low >= high:
                raise ValueError(f"{name}-axis limits must be finite and increasing.")
        for name, step in (("x", self.x_tick_step), ("y", self.y_tick_step)):
            if step is not None and (not math.isfinite(step) or step <= 0):
                raise ValueError(f"{name}-axis tick step must be positive and finite.")
        if self.kind == "azimuth_polar" and self.x_limits is not None:
            if self.x_limits[1] - self.x_limits[0] > 360.0 + 1.0e-9:
                raise ValueError("Polar azimuth limits may span at most 360 degrees.")


@dataclass(frozen=True)
class PlotPlacement:
    """A plot assigned to one fixed frame on a slide."""

    plot: PlotSpec
    frame: Rect
    slot_index: int
    row_index: int
    column_index: int


@dataclass(frozen=True)
class SlidePlan:
    """One presentation slide, suitable for both preview and COM export."""

    title: str
    footer: str
    layout: LayoutKind
    plots: tuple[PlotPlacement, ...]
    master_legend: tuple[LegendEntry, ...] = ()

    def __post_init__(self) -> None:
        geometry = geometry_for_layout(self.layout)
        if not self.plots:
            raise ValueError("A report slide must contain at least one plot.")
        if len(self.plots) > len(geometry.plot_frames):
            raise ValueError(f"Layout {self.layout!r} cannot hold that many plots.")
        seen_slots: set[int] = set()
        for placement in self.plots:
            if placement.slot_index in seen_slots:
                raise ValueError("A slide cannot place two plots in the same slot.")
            if not 0 <= placement.slot_index < len(geometry.plot_frames):
                raise ValueError("Plot slot is outside the selected slide layout.")
            expected = geometry.plot_frames[placement.slot_index]
            if placement.frame != expected:
                raise ValueError("Plot placement does not match the fixed slide geometry.")
            expected_columns = 3 if self.layout == "azimuth_3x2" else 1
            expected_row, expected_column = divmod(
                placement.slot_index, expected_columns
            )
            if (placement.row_index, placement.column_index) != (
                expected_row,
                expected_column,
            ):
                raise ValueError("Plot row/column identity does not match its fixed slot.")
            seen_slots.add(placement.slot_index)


def _master_legend_entries(plots: Sequence[PlotSpec]) -> tuple[LegendEntry, ...]:
    """Return one stable legend signature shared by every supplied plot."""

    signatures: list[tuple[LegendEntry, ...]] = []
    for plot in plots:
        signatures.append(
            tuple(
                LegendEntry(
                    label=series.label,
                    series_index=index,
                    color=series.color,
                    line_style=series.line_style,
                    line_width=series.line_width,
                )
                for index, series in enumerate(plot.series)
                if str(series.label).strip()
            )
        )
    if not signatures or not signatures[0]:
        return ()
    if any(signature != signatures[0] for signature in signatures[1:]):
        raise ValueError(
            "A master legend requires every plot to use the same labeled series "
            "in the same order and with the same line styles."
        )
    return signatures[0]


@dataclass(frozen=True)
class PresentationPlan:
    """A complete, deterministic report plan."""

    slides: tuple[SlidePlan, ...]

    def __post_init__(self) -> None:
        if not self.slides:
            raise ValueError("Select at least one plot before exporting PowerPoint.")
        ids = [placement.plot.plot_id for slide in self.slides for placement in slide.plots]
        duplicates = sorted({plot_id for plot_id in ids if ids.count(plot_id) > 1})
        if duplicates:
            raise ValueError(
                "plot_id values must be unique across a report: " + ", ".join(duplicates)
            )

    @property
    def plot_count(self) -> int:
        return sum(len(slide.plots) for slide in self.slides)


def _normalized_slide_titles(
    titles: str | Sequence[str], count: int
) -> tuple[str, ...]:
    if isinstance(titles, str):
        return (titles,) * count
    values = tuple(str(value) for value in titles)
    if len(values) != count:
        raise ValueError(f"Expected {count} slide titles but received {len(values)}.")
    return values


def _normalized_polarization_labels(
    labels: str | Sequence[str] | None,
    count: int,
) -> tuple[str, ...] | None:
    """Return one nonblank polarization label per plot when requested."""

    if labels is None:
        return None
    values = (str(labels).strip(),) * count if isinstance(labels, str) else tuple(
        str(value).strip() for value in labels
    )
    if len(values) != count:
        raise ValueError(
            f"Expected {count} polarization labels but received {len(values)}."
        )
    if any(not value for value in values):
        raise ValueError("PowerPoint polarization labels must be nonblank.")
    return values


def _section_slide_title(base_title: str, polarization: str | None) -> str:
    """Keep the master title concise; cut details remain in the plot title."""

    base = str(base_title).strip()
    if not polarization:
        return base
    suffix = f" — {polarization}"
    if base.casefold().endswith(suffix.casefold()):
        return base
    return f"{base}{suffix}" if base else polarization


def plan_azimuth_slides(
    plots: Sequence[PlotSpec],
    *,
    slide_titles: str | Sequence[str] = "Azimuth Sweeps",
    footer: str = "",
    master_legend: bool = False,
    polarization_labels: str | Sequence[str] | None = None,
) -> PresentationPlan:
    """Chunk angular or statistical panels into deterministic 3x2 slides.

    When ``polarization_labels`` supplies one label per plot, each polarization
    is paginated independently in first-seen order.  A partially filled page
    therefore keeps its blank slots instead of being filled by another
    polarization.  Scalar slide titles receive a concise polarization suffix;
    explicit title sequences remain exact.
    """

    plot_values = tuple(plots)
    if not plot_values:
        raise ValueError("Select at least one azimuth plot.")
    if any(
        plot.kind not in ("azimuth_rect", "azimuth_polar", "elevation", "cdf", "exceedance", "sector_stats")
        for plot in plot_values
    ):
        raise ValueError(
            "Angular slides can contain only rectangular azimuth, polar azimuth, "
            "elevation, or statistical plots."
        )
    labels = _normalized_polarization_labels(
        polarization_labels,
        len(plot_values),
    )
    legend_entries = _master_legend_entries(plot_values) if master_legend else ()
    if legend_entries:
        plot_values = tuple(replace(plot, show_legend=False) for plot in plot_values)
    geometry = azimuth_3x2_geometry()

    if labels is None:
        sections: tuple[tuple[str | None, tuple[PlotSpec, ...]], ...] = (
            (None, plot_values),
        )
    else:
        section_order = tuple(dict.fromkeys(labels))
        sections = tuple(
            (
                label,
                tuple(
                    plot
                    for plot, plot_label in zip(plot_values, labels)
                    if plot_label == label
                ),
            )
            for label in section_order
        )

    pages = tuple(
        (label, section_plots[offset : offset + 6])
        for label, section_plots in sections
        for offset in range(0, len(section_plots), 6)
    )
    if isinstance(slide_titles, str):
        titles = tuple(
            _section_slide_title(slide_titles, label) for label, _chunk in pages
        )
    else:
        titles = _normalized_slide_titles(slide_titles, len(pages))
    slides: list[SlidePlan] = []
    for slide_index, (_label, chunk) in enumerate(pages):
        placements = tuple(
            PlotPlacement(
                plot,
                geometry.plot_frames[slot],
                slot,
                slot // 3,
                slot % 3,
            )
            for slot, plot in enumerate(chunk)
        )
        slides.append(
            SlidePlan(
                title=titles[slide_index],
                footer=str(footer),
                layout="azimuth_3x2",
                plots=placements,
                master_legend=legend_entries,
            )
        )
    return PresentationPlan(tuple(slides))


def plan_frequency_slides(
    plots: Sequence[PlotSpec],
    *,
    slide_titles: str | Sequence[str] | None = None,
    footer: str = "",
    master_legend: bool = False,
    polarization_labels: str | Sequence[str] | None = None,
) -> PresentationPlan:
    """Place each frequency-sweep plot on its own full-size slide.

    When polarization labels accompany a scalar deck title, the slide title is
    only ``deck title — polarization``.  The complete cut description remains
    visible as the plot title, avoiding overflow in the fixed one-line master
    title frame.
    """

    plot_values = tuple(plots)
    if not plot_values:
        raise ValueError("Select at least one frequency-sweep plot.")
    if any(plot.kind != "frequency" for plot in plot_values):
        raise ValueError("Frequency-sweep slides can contain only frequency plots.")
    labels = _normalized_polarization_labels(
        polarization_labels,
        len(plot_values),
    )
    legend_entries = _master_legend_entries(plot_values) if master_legend else ()
    if legend_entries:
        plot_values = tuple(replace(plot, show_legend=False) for plot in plot_values)
    if labels is not None and (slide_titles is None or isinstance(slide_titles, str)):
        base_title = "Frequency Sweeps" if slide_titles is None else slide_titles
        titles = tuple(
            _section_slide_title(base_title, label) for label in labels
        )
    else:
        titles = (
            tuple(plot.title for plot in plot_values)
            if slide_titles is None
            else _normalized_slide_titles(slide_titles, len(plot_values))
        )
    geometry = frequency_single_geometry()
    slides = tuple(
        SlidePlan(
            title=titles[index],
            footer=str(footer),
            layout="frequency_single",
            plots=(PlotPlacement(plot, geometry.plot_frames[0], 0, 0, 0),),
            master_legend=legend_entries,
        )
        for index, plot in enumerate(plot_values)
    )
    return PresentationPlan(slides)


def plan_figure_slide(
    plot: PlotSpec, *, slide_title: str, footer: str = ""
) -> PresentationPlan:
    """Place one captured canvas on its own full-size slide."""

    if plot.kind != "figure":
        raise ValueError("Figure slides can contain only captured figures.")
    frame = frequency_single_geometry().plot_frames[0]
    return PresentationPlan((
        SlidePlan(
            title=str(slide_title),
            footer=str(footer),
            layout="frequency_single",
            plots=(PlotPlacement(plot, frame, 0, 0, 0),),
        ),
    ))


def prefix_plot_ids(plan: PresentationPlan, prefix: str) -> PresentationPlan:
    """Return a copy whose plot IDs stay unique beside other deck sections."""

    return PresentationPlan(tuple(
        replace(slide, plots=tuple(
            replace(
                placement,
                plot=replace(placement.plot, plot_id=f"{prefix}{placement.plot.plot_id}"),
            )
            for placement in slide.plots
        ))
        for slide in plan.slides
    ))


def combine_plans(*plans: PresentationPlan) -> PresentationPlan:
    """Combine independently planned sections in the supplied order."""

    return PresentationPlan(tuple(slide for plan in plans for slide in plan.slides))


@dataclass(frozen=True)
class PlotRenderStyle:
    """Stable visual settings shared by slide preview and final export."""

    background: str = "#ffffff"
    axes_background: str = "#ffffff"
    text: str = "#172033"
    grid: str = "#b7c0ca"
    axes_edge: str = "#48566a"
    default_colors: tuple[str, ...] = (
        "#1f5f99",
        "#d97706",
        "#198754",
        "#8b5cf6",
        "#c2415d",
        "#0e7490",
    )
    font_family: str = "Arial"


def _safe_asset_name(plot_id: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", plot_id.strip()).strip("._")
    return stem[:80] or "plot"


def _inclusive_ticks(low: float, high: float, step: float) -> list[float]:
    """Return stable inclusive ticks while rejecting accidental huge grids."""

    count = int(math.floor((high - low) / step + 1e-9)) + 1
    if count > 1_000:
        raise ValueError("Tick step would create more than 1,000 tick marks.")
    return [low + index * step for index in range(max(count, 1))]


def _signed_degree_label(value: float) -> str:
    normalized = (value + 180.0) % 360.0 - 180.0
    if math.isclose(normalized, -180.0, abs_tol=1e-9) and value > 0:
        normalized = 180.0
    if math.isclose(normalized, 0.0, abs_tol=1e-9):
        normalized = 0.0
    rounded = round(normalized)
    number = (
        str(int(rounded))
        if math.isclose(normalized, rounded, abs_tol=1e-9)
        else f"{normalized:g}"
    )
    return f"{number}°"


def _default_polar_limits(series: Sequence["PlotSeries"]) -> tuple[float, float]:
    """Choose a full-circle theta span matching the data's angle convention."""

    finite = [
        x_value
        for item in series
        for x_value, y_value in zip(item.x, item.y)
        if math.isfinite(x_value) and math.isfinite(y_value)
    ]
    if finite and min(finite) >= 0.0 and max(finite) > 180.0:
        return (0.0, 360.0)
    return (-180.0, 180.0)


def polar_degree_ticks(
    limits: tuple[float, float] | None = None,
    step: float | None = None,
) -> tuple[tuple[float, str], ...]:
    """Return polar tick positions and signed-degree labels.

    Positions remain in the caller's input convention while labels are wrapped
    to ``[-180, 180]``.  A duplicated full-circle endpoint is omitted.
    """

    low, high = limits or (-180.0, 180.0)
    tick_step = step or 45.0
    if not all(math.isfinite(value) for value in (low, high, tick_step)):
        raise ValueError("Polar tick limits and step must be finite.")
    if low >= high or tick_step <= 0:
        raise ValueError("Polar tick limits must increase and step must be positive.")
    ticks = _inclusive_ticks(low, high, tick_step)
    if (
        len(ticks) > 1
        and math.isclose((ticks[-1] - ticks[0]) % 360.0, 0.0, abs_tol=1e-9)
    ):
        ticks.pop()
    return tuple((value, _signed_degree_label(value)) for value in ticks)


@plain_names
def render_master_legend_png(
    entries: Sequence[LegendEntry],
    output_path: str | os.PathLike[str],
    *,
    width_points: float,
    height_points: float,
    dpi: int = 160,
    style: PlotRenderStyle = PlotRenderStyle(),
) -> Path:
    """Render one transparent, single-row dataset legend for a slide header."""

    values = tuple(entries)
    if not values:
        raise ValueError("A master legend needs at least one labeled series.")
    if width_points <= 0 or height_points <= 0:
        raise ValueError("Master legend dimensions must be positive.")
    if dpi < 72:
        raise ValueError("Master legend rendering DPI must be at least 72.")

    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D

    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure = Figure(
        figsize=(width_points / POINTS_PER_INCH, height_points / POINTS_PER_INCH),
        dpi=dpi,
        facecolor="none",
    )
    canvas = FigureCanvasAgg(figure)
    handles = [
        Line2D(
            (),
            (),
            color=(
                entry.color
                or style.default_colors[entry.series_index % len(style.default_colors)]
            ),
            linestyle=entry.line_style,
            linewidth=entry.line_width,
            label=entry.label,
        )
        for entry in values
    ]
    total_characters = sum(len(entry.label) for entry in values)
    font_size = 8.5
    if len(values) > 6 or total_characters > 90:
        font_size = 7.5
    if len(values) > 9 or total_characters > 140:
        font_size = 6.5
    legend_artist = figure.legend(
        handles=handles,
        labels=[entry.label for entry in values],
        loc="center",
        ncol=len(values),
        frameon=False,
        bbox_to_anchor=(0.01, 0.0, 0.98, 1.0),
        borderaxespad=0.0,
        handlelength=2.4,
        handletextpad=0.45,
        columnspacing=1.0,
        prop={"family": style.font_family, "size": font_size},
        labelcolor=style.text,
    )
    canvas.draw()
    legend_bounds = legend_artist.get_window_extent(canvas.get_renderer())
    figure_bounds = figure.bbox
    if (
        legend_bounds.width > figure_bounds.width * 0.98
        or legend_bounds.height > figure_bounds.height * 0.98
    ):
        figure.clear()
        raise ValueError(
            "The master legend does not fit in the slide header. Shorten "
            "dataset names, select fewer overlays, or choose per-plot/no legend."
        )
    figure.savefig(
        destination,
        format="png",
        dpi=dpi,
        transparent=True,
        bbox_inches=None,
        pad_inches=0.0,
    )
    figure.clear()
    return destination


def _text_width(text: str, size: float, family: str, weight: str = "bold") -> float:
    """Width in points of one line of text."""

    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import text_to_path

    font = FontProperties(family=family, weight=weight, size=size)
    return text_to_path.get_text_width_height_descent(text, font, ismath=False)[0]


def _word_widths(
    words: Sequence[str], family: str, weight: str = "bold"
) -> tuple[list[float], float]:
    """Widths of words and of a space at 1 point, with 2 % for other renderers."""

    widths = [_text_width(word, 100.0, family, weight) / 98.0 for word in words]
    space = (_text_width("x x", 100.0, family, weight)
             - _text_width("xx", 100.0, family, weight)) / 98.0
    return widths, space


def _break_lines(
    words: Sequence[str], widths: Sequence[float], space: float, limit: float
) -> list[str]:
    """Fill lines up to ``limit`` with whole words."""

    lines: list[list[str]] = [[]]
    filled = 0.0
    for word, width in zip(words, widths):
        if lines[-1] and filled + space + width > limit:
            lines.append([])
        filled = filled + space + width if lines[-1] else width
        lines[-1].append(word)
    return [" ".join(line) for line in lines]


def wrap_text(
    text: str, width: float, size: float, *, family: str = "Arial", weight: str = "normal"
) -> str:
    """Break text into lines no wider than ``width`` points."""

    wrapped: list[str] = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split()
        wrapped += _break_lines(words, *_word_widths(words, family, weight), width / size)
    return "\n".join(wrapped)


def fit_slide_title(
    text: str, box: Rect, size: float, *, family: str = "Arial"
) -> tuple[float, str]:
    """Return the largest font size that keeps a title in its box, and its lines.

    PowerPoint wraps a long title onto the plots below it. A smaller size keeps
    it on one line, or on as many lines as the box is high enough for.
    """

    return _fit_title(text, box, size, family)[:2]


def slide_title_warnings(plan: "PresentationPlan") -> tuple[str, ...]:
    """Name titles that leave their box even in the smallest letters, such as one very long word."""

    boxes = {slide.title: geometry_for_layout(slide.layout).title for slide in plan.slides}
    return tuple(
        f"The slide title “{title[:40]}{'…' if len(title) > 40 else ''}” is too long for its box, "
        "even in the smallest letters. Shorten it."
        for title, box in boxes.items()
        if not _fit_title(title, box, SLIDE_TITLE_FONT_SIZE_POINTS, "Arial")[2]
    )


def _fit_title(text: str, box: Rect, size: float, family: str) -> tuple[float, str, bool]:
    words = str(text).split()
    if not words:
        return float(size), str(text), True
    widths, space = _word_widths(words, family)
    fitted = float(size)
    while True:
        lines = _break_lines(words, widths, space, box.width / fitted)
        fits = max(widths) * fitted <= box.width and (
            len(lines) == 1 or 1.2 * fitted * len(lines) <= box.height
        )
        if fits or fitted <= 0.2 * size:
            return fitted, "\n".join(lines), fits
        fitted -= 0.02 * size


def _write_figure_png(
    plot: PlotSpec, destination: Path, aspect: float, background: str
) -> Path:
    """Write a captured canvas at its own resolution, padded to its frame."""

    from PIL import Image

    with Image.open(io.BytesIO(plot.image_png)) as image:
        width, height = image.size
        if math.isclose(width / height, aspect, rel_tol=0.01):
            destination.write_bytes(plot.image_png)
            return destination
        # Pad instead of stretching: the frame's shape is fixed on the slide.
        size = (max(width, round(height * aspect)), max(height, round(width / aspect)))
        page = Image.new("RGB", size, background)
        page.paste(
            image.convert("RGB"), ((size[0] - width) // 2, (size[1] - height) // 2)
        )
        page.save(destination, format="PNG")
    return destination


@plain_names
def render_plot_png(
    plot: PlotSpec,
    output_path: str | os.PathLike[str],
    *,
    width_points: float,
    height_points: float,
    dpi: int = 160,
    style: PlotRenderStyle = PlotRenderStyle(),
) -> Path:
    """Render one plot to an opaque PNG without importing Qt or pyplot."""

    if width_points <= 0 or height_points <= 0:
        raise ValueError("Rendered plot dimensions must be positive.")
    if dpi < 72:
        raise ValueError("Plot rendering DPI must be at least 72.")

    # Local imports keep planning and fake-COM tests lightweight.
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import FixedLocator, MultipleLocator
    from GRIM_Backend.plotting.modes.common import singleton_line_markers

    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if plot.kind == "figure":
        return _write_figure_png(
            plot, destination, width_points / height_points, style.background
        )
    figure = Figure(
        figsize=(width_points / POINTS_PER_INCH, height_points / POINTS_PER_INCH),
        dpi=dpi,
        facecolor=style.background,
    )
    FigureCanvasAgg(figure)
    if plot.kind == "azimuth_polar":
        from GRIM_Backend.plotting.polar_axes import GrimPolarAxes

        axes = figure.add_subplot(111, axes_class=GrimPolarAxes)
        figure.subplots_adjust(
            left=0.13, right=0.87, bottom=0.15,
            top=_multi_plot_axes_top(plot, height_points),
        )
    else:
        axes = figure.add_subplot(111)
        if width_points / height_points > 1.7:
            figure.subplots_adjust(left=0.10, right=0.975, bottom=0.145, top=0.89)
        else:
            figure.subplots_adjust(
                left=0.17, right=0.97, bottom=0.20,
                top=_multi_plot_axes_top(plot, height_points),
            )
    axes.set_facecolor(style.axes_background)
    axes.tick_params(colors=style.text, labelsize=7.5 if width_points < 400 else 10)
    for spine in axes.spines.values():
        spine.set_color(style.axes_edge)

    for index, series in enumerate(plot.series):
        x_values = series.x
        if plot.kind == "azimuth_polar":
            x_values = tuple(math.radians(value) for value in x_values)
        # A line needs two consecutive finite samples. A sample without a finite
        # neighbor would otherwise draw no ink at all, so it gets a marker.
        markers = singleton_line_markers(series.x, series.y)
        if markers:
            markers.update(marker="o", markersize=max(3.0, series.line_width * 2.5))
        axes.plot(
            x_values,
            series.y,
            # Matplotlib leaves labels that begin with "_" out of the legend.
            label=(f" {series.label}" if series.label.startswith("_") else series.label) or None,
            color=series.color or style.default_colors[index % len(style.default_colors)],
            linestyle=series.line_style,
            linewidth=series.line_width,
            drawstyle=series.draw_style,
            **markers,
        )

    if plot.kind == "azimuth_polar":
        axes.set_theta_zero_location("N")
        axes.set_theta_direction(-1)
        polar_low, polar_high = plot.x_limits or _default_polar_limits(plot.series)
        # Always pin the theta span: setting ticks below would otherwise
        # autoscale theta to the union of the tick and data ranges (e.g.
        # [-180, 360]) and draw only part of the pattern.
        axes.set_thetamin(polar_low)
        axes.set_thetamax(polar_high)
        polar_step = plot.x_tick_step or 45.0
        polar_ticks = polar_degree_ticks((polar_low, polar_high), polar_step)
        axes.set_xticks([math.radians(value) for value, _label in polar_ticks])
        axes.set_xticklabels([label for _value, label in polar_ticks])
    elif plot.x_limits is not None:
        axes.set_xlim(*plot.x_limits)
    if plot.y_limits is not None:
        axes.set_ylim(*plot.y_limits)
    if plot.kind != "azimuth_polar" and plot.x_tick_step is not None:
        if plot.x_limits is not None:
            axes.xaxis.set_major_locator(
                FixedLocator(_inclusive_ticks(*plot.x_limits, plot.x_tick_step))
            )
        else:
            axes.xaxis.set_major_locator(MultipleLocator(plot.x_tick_step))
    if plot.y_tick_step is not None:
        if plot.y_limits is not None:
            axes.yaxis.set_major_locator(
                FixedLocator(_inclusive_ticks(*plot.y_limits, plot.y_tick_step))
            )
        else:
            axes.yaxis.set_major_locator(MultipleLocator(plot.y_tick_step))
    title_size = 9.5 if width_points < 400 else 14.0
    # The title is centered on the axes; shrink one that would leave the picture.
    center = (figure.subplotpars.left + figure.subplotpars.right) / 2
    room = 2 * min(center, 1 - center) * width_points - 6.0
    needed = max(_text_width(line, title_size, style.font_family) for line in plot.title.split("\n"))
    axes.set_title(
        plot.title,
        color=style.text,
        fontsize=title_size * min(1.0, room / max(needed, 1.0)),
        fontweight="bold",
        fontfamily=style.font_family,
        pad=5,
    )
    if plot.kind != "azimuth_polar":
        axes.set_xlabel(
            plot.x_label,
            color=style.text,
            fontsize=8 if width_points < 400 else 11,
            fontfamily=style.font_family,
            # Leave room for a second line of notes below the label.
            labelpad=1 if "\n" in plot.note else None,
        )
    axes.set_ylabel(
        plot.y_label,
        color=style.text,
        fontsize=8 if width_points < 400 else 11,
        fontfamily=style.font_family,
        # On polar axes the radial label sits beside the -90 deg theta tick;
        # pad it clear of that tick label.
        labelpad=(27 if width_points < 400 else 30) if plot.kind == "azimuth_polar" else None,
    )
    axes.grid(plot.show_grid, color=style.grid, linewidth=0.55, alpha=0.7)
    if plot.note:
        # Keep population qualifications outside the data area so they do
        # not cover the low-probability part of a CDF or a low sector score.
        figure.text(figure.subplotpars.left, 0.005 if "\n" in plot.note else 0.015, plot.note,
                    fontsize=6 if width_points < 400 else 9, color=style.text,
                    fontfamily=style.font_family, va="bottom")
    labels = [series.label for series in plot.series if series.label]
    if plot.show_legend and labels:
        axes.legend(
            loc="upper right",
            fontsize=6.5 if width_points < 400 else 9,
            framealpha=0.88,
        )
    figure.savefig(
        destination,
        format="png",
        dpi=dpi,
        facecolor=style.background,
        transparent=False,
    )
    figure.clear()
    return destination


def render_plan_images(
    plan: PresentationPlan,
    output_directory: str | os.PathLike[str],
    *,
    dpi: int = 160,
    style: PlotRenderStyle = PlotRenderStyle(),
    renderer: Callable[..., Path] = render_plot_png,
    legend_renderer: Callable[..., Path] = render_master_legend_png,
) -> dict[RenderedImageKey, Path]:
    """Render every placement to its own predictably named PNG file."""

    output_dir = Path(output_directory).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    rendered: dict[RenderedImageKey, Path] = {}
    for slide_index, slide in enumerate(plan.slides):
        if slide.master_legend:
            geometry = geometry_for_layout(slide.layout)
            legend_path = output_dir / f"slide_{slide_index + 1:03d}_master_legend.png"
            legend_result = legend_renderer(
                slide.master_legend,
                legend_path,
                width_points=geometry.master_legend.width,
                height_points=geometry.master_legend.height,
                dpi=dpi,
                style=style,
            )
            legend_result_path = Path(legend_result).resolve()
            if not legend_result_path.is_file():
                raise RuntimeError(
                    f"Master legend renderer did not create {legend_result_path}."
                )
            rendered[(slide_index, MASTER_LEGEND_IMAGE_INDEX)] = legend_result_path
        for placement_index, placement in enumerate(slide.plots):
            name = (
                f"slide_{slide_index + 1:03d}_slot_{placement.slot_index + 1}_"
                f"{_safe_asset_name(placement.plot.plot_id)}.png"
            )
            path = output_dir / name
            result = renderer(
                placement.plot,
                path,
                width_points=placement.frame.width,
                height_points=placement.frame.height,
                dpi=dpi,
                style=style,
            )
            result_path = Path(result).resolve()
            if not result_path.is_file():
                raise RuntimeError(f"Plot renderer did not create {result_path}.")
            rendered[(slide_index, placement_index)] = result_path
    return rendered


class PresentationWriter(Protocol):
    """Boundary used by :func:`export_powerpoint_report` for fake testing."""

    def write(
        self,
        plan: PresentationPlan,
        rendered_images: Mapping[RenderedImageKey, Path],
        output_path: Path,
        *,
        template_path: Path | None = None,
        template_layouts: TemplateLayoutNames | None = None,
    ) -> Sequence[str] | None:
        """Write the file. Return what the user should know about it, if anything."""


def _normalize_template_layouts(
    values: Mapping[str, str] | None,
) -> dict[LayoutKind, str]:
    """Validate and freeze optional layout-family to custom-layout names."""

    result: dict[LayoutKind, str] = {}
    for raw_kind, raw_selector in (values or {}).items():
        kind = str(raw_kind).strip()
        selector = str(raw_selector).strip()
        if kind == "azimuth_3x2":
            if selector:
                result["azimuth_3x2"] = selector
        elif kind == "frequency_single":
            if selector:
                result["frequency_single"] = selector
        else:
            raise ValueError(f"Unknown PowerPoint layout family: {raw_kind!r}")
    return result


def _office_rgb(red: int, green: int, blue: int) -> int:
    return int(red) + int(green) * 256 + int(blue) * 65536


def _collection_item(collection: Any, index: int) -> Any:
    """Support both late-bound COM collections and simple test fakes."""

    try:
        return collection.Item(index)
    except (AttributeError, TypeError):
        return collection(index)


class PowerPointComBridge:
    """Write a report without taking ownership of a running PowerPoint app."""

    def __init__(
        self,
        application_factory: Callable[[], Any] | None = None,
        *,
        temporary_parent: str | os.PathLike[str] | None = None,
    ) -> None:
        self._application_factory = application_factory
        self._temporary_parent = temporary_parent

    @staticmethod
    def _require_com() -> None:
        if sys.platform != "win32":
            raise RuntimeError("PowerPoint export requires Windows.")
        if pythoncom is None or win32com is None:
            raise RuntimeError(pywin32_problem)

    def _new_application(self) -> tuple[Any, bool]:
        if self._application_factory is not None:
            return self._application_factory(), False
        self._require_com()
        assert pythoncom is not None and win32com is not None
        pythoncom.CoInitialize()
        try:
            try:
                application = win32com.client.GetActiveObject(
                    "PowerPoint.Application"
                )
            except Exception:
                application = win32com.client.DispatchEx("PowerPoint.Application")
        except Exception:
            pythoncom.CoUninitialize()
            raise
        return application, True

    def preflight(self) -> None:
        """Fail before plot rendering when desktop PowerPoint is unavailable."""

        application = None
        com_initialized = False
        try:
            application, com_initialized = self._new_application()
        except Exception as exc:
            raise RuntimeError(
                f"PowerPoint export is unavailable: {exc}"
            ) from exc
        finally:
            # PowerPoint is a shared, single-instance COM server. Releasing our
            # reference is safe; Application.Quit() is not, even if it appears
            # empty, because a user presentation can arrive concurrently.
            application = None
            if com_initialized and pythoncom is not None:
                pythoncom.CoUninitialize()

    @contextmanager
    def _template_copy(self, template_path: Path | None) -> Iterator[Path | None]:
        """Yield GRIM's own copy of the template, and delete it afterward.

        Asked to open a file that is open already, PowerPoint returns the
        presentation the user has open, even with ``Untitled`` and ``ReadOnly``.
        GRIM would then edit and close that one, and unsaved work would be lost.
        """

        if template_path is None:
            yield None
            return
        source = Path(template_path)
        if self._temporary_parent is not None:
            Path(self._temporary_parent).mkdir(parents=True, exist_ok=True)
        folder = Path(
            tempfile.mkdtemp(prefix="grim-ppt-template-", dir=self._temporary_parent)
        ).resolve()
        try:
            copy = folder / f"{uuid.uuid4().hex}{source.suffix}"
            try:
                shutil.copyfile(source, copy)
            except OSError as exc:
                raise RuntimeError(
                    f"GRIM could not copy the PowerPoint template {source.name} "
                    f"to {folder.parent}: {exc.strerror or exc}"
                ) from exc
            yield copy
        finally:
            # Nothing here may raise, or a finished report would be thrown away.
            _delete_folder(folder)

    def preflight_template(self, template_path: Path, selectors: Sequence[str]) -> list[str]:
        """Resolve actual PowerPoint master/layout names on GRIM's own copy.

        Returns a hint for each layout whose title GRIM's pictures would cover
        or whose title box doesn't wrap its text.
        """

        with self._template_copy(template_path) as copy:
            return self._check_layouts(copy, selectors)

    def _check_layouts(self, template_path: Path, selectors: Sequence[str]) -> list[str]:
        hints: list[str] = []
        application = presentation = None
        initialized = False
        try:
            application, initialized = self._new_application()
            presentation = self._open_presentation(application, template_path)
            for selector in selectors:
                if str(selector).strip():
                    name = str(selector).strip()
                    layout = self._find_custom_layout(presentation, name)
                    for hint in (self._covered_title_hint(presentation, layout, name),
                                 self._unwrapped_title_hint(layout, name)):
                        if hint and hint not in hints:
                            hints.append(hint)
            return hints
        finally:
            try:
                if presentation is not None:
                    presentation.Close()
            finally:
                presentation = None
                application = None
                if initialized and pythoncom is not None:
                    pythoncom.CoUninitialize()

    @staticmethod
    def _open_presentation(application: Any, template_path: Path | None) -> Any:
        if template_path is None:
            presentation = application.Presentations.Add(WithWindow=MSO_FALSE)
            try:
                presentation.PageSetup.SlideWidth = SLIDE_WIDTH_POINTS
                presentation.PageSetup.SlideHeight = SLIDE_HEIGHT_POINTS
            except BaseException:
                # Nobody else knows of this one, and it has no window.
                with suppress(Exception):
                    presentation.Close()
                raise
            return presentation
        return application.Presentations.Open(
            str(template_path),
            ReadOnly=MSO_TRUE,
            Untitled=MSO_TRUE,
            WithWindow=MSO_FALSE,
        )

    @staticmethod
    def _delete_leading_slides(presentation: Any, count: int) -> None:
        """Delete seed slides after report slides reference their layouts."""

        for _index in range(int(count)):
            _collection_item(presentation.Slides, 1).Delete()

    @staticmethod
    def _custom_layout_catalog(
        presentation: Any,
    ) -> tuple[tuple[str, str, str, Any], ...]:
        """Return ``(master, design, layout, COM layout)`` entries."""

        entries: list[tuple[str, str, str, Any]] = []
        designs = presentation.Designs
        for design_index in range(1, int(designs.Count) + 1):
            design = _collection_item(designs, design_index)
            design_name = str(getattr(design, "Name", "") or "").strip()
            if not design_name:
                design_name = f"Design {design_index}"
            master = design.SlideMaster
            master_name = str(getattr(master, "Name", "") or "").strip()
            if not master_name:
                master_name = design_name
            layouts = master.CustomLayouts
            for layout_index in range(1, int(layouts.Count) + 1):
                layout = _collection_item(layouts, layout_index)
                layout_name = str(getattr(layout, "Name", "") or "").strip()
                if not layout_name:
                    layout_name = f"Layout {layout_index}"
                entries.append((master_name, design_name, layout_name, layout))
        return tuple(entries)

    @classmethod
    def _find_custom_layout(cls, presentation: Any, selector: str) -> Any:
        """Resolve ``Layout`` or ``Master :: Layout`` without guessing."""

        requested = str(selector).strip()
        if not requested:
            raise ValueError("A PowerPoint custom-layout name cannot be blank.")
        requested_design: str | None = None
        requested_layout = requested
        if "::" in requested:
            requested_design, requested_layout = (
                part.strip() for part in requested.split("::", 1)
            )
            if not requested_design or not requested_layout:
                raise ValueError(
                    "Qualified PowerPoint layouts must use 'Master :: Layout'."
                )

        catalog = cls._custom_layout_catalog(presentation)
        layout_key = requested_layout.casefold()
        design_key = requested_design.casefold() if requested_design else None
        matches = [
            (index, master_name, design_name, layout_name, layout)
            for index, (master_name, design_name, layout_name, layout) in enumerate(
                catalog
            )
            if layout_name.casefold() == layout_key
            and (
                design_key is None
                or master_name.casefold() == design_key
                or design_name.casefold() == design_key
            )
        ]
        if len(matches) == 1:
            return matches[0][4]

        options: list[tuple[str, bool]] = []
        for master_name, design_name, layout_name, _layout in catalog:
            layout_name_key = layout_name.casefold()

            def qualifier_count(qualifier: str) -> int:
                qualifier_key = qualifier.casefold()
                return sum(
                    1
                    for other_master, other_design, other_layout, _other in catalog
                    if other_layout.casefold() == layout_name_key
                    and (
                        other_master.casefold() == qualifier_key
                        or other_design.casefold() == qualifier_key
                    )
                )

            if qualifier_count(master_name) == 1:
                options.append((f"{master_name} :: {layout_name}", True))
            elif qualifier_count(design_name) == 1:
                options.append((f"{design_name} :: {layout_name}", True))
            else:
                options.append(
                    (
                        "rename required for "
                        f"master={master_name!r}, design={design_name!r}, "
                        f"layout={layout_name!r}",
                        False,
                    )
                )
        available_options = tuple(dict.fromkeys(option for option, _usable in options))
        available = ", ".join(available_options) or "(none)"
        if len(matches) > 1 and requested_design is None:
            matching_options = [options[index] for index, *_rest in matches]
            if any(not usable for _option, usable in matching_options):
                raise ValueError(
                    f"PowerPoint custom layout {requested_layout!r} appears more "
                    "than once and at least one duplicate cannot be selected by "
                    "name. Rename the duplicate layout, master, or design in "
                    f"PowerPoint. Available layouts: {available}"
                )
            raise ValueError(
                f"PowerPoint custom layout {requested_layout!r} exists more than "
                "once. Use 'Master :: Layout'; a unique Design name is also "
                "accepted. Available layouts: "
                f"{available}"
            )
        if len(matches) > 1:
            raise ValueError(
                f"PowerPoint custom layout {requested!r} is still ambiguous. "
                "Choose a unique Master/Design qualifier shown below or rename "
                f"the duplicate in PowerPoint. Available layouts: {available}"
            )
        raise ValueError(
            f"PowerPoint custom layout {requested!r} was not found. "
            f"Available layouts: {available}"
        )

    @classmethod
    def _resolve_plan_layouts(
        cls,
        presentation: Any,
        plan: PresentationPlan,
        template_layouts: TemplateLayoutNames,
    ) -> dict[LayoutKind, Any]:
        used = {slide.layout for slide in plan.slides}
        return {
            kind: cls._find_custom_layout(presentation, selector)
            for kind, selector in template_layouts.items()
            if kind in used
        }

    @staticmethod
    def _add_text(
        slide: Any,
        box: Rect,
        text: str,
        *,
        size: float,
        bold: bool,
        alignment: int,
        color: int,
        font_name: str = "Arial",
    ) -> Any:
        shape = slide.Shapes.AddTextbox(
            MSO_TEXT_ORIENTATION_HORIZONTAL,
            box.left,
            box.top,
            box.width,
            box.height,
        )
        frame = shape.TextFrame
        frame.MarginLeft = 0
        frame.MarginRight = 0
        frame.MarginTop = 0
        frame.MarginBottom = 0
        text_range = frame.TextRange
        text_range.Text = str(text)
        text_range.Font.Name = font_name
        text_range.Font.Size = float(size)
        text_range.Font.Bold = MSO_TRUE if bold else MSO_FALSE
        text_range.Font.Color.RGB = color
        text_range.ParagraphFormat.Alignment = alignment
        return shape

    @staticmethod
    def _keep_shape_size(shape: Any) -> None:
        """Stop a shape from growing with its text, over the page's edge and plots."""

        try:
            if int(shape.TextFrame.AutoSize) == PP_AUTO_SIZE_SHAPE_TO_FIT_TEXT:
                shape.TextFrame.AutoSize = PP_AUTO_SIZE_NONE
        except Exception:
            pass

    @staticmethod
    def _covered_title_hint(presentation: Any, layout: Any, name: str) -> str:
        """Say so if a layout's title reaches under GRIM's legend and plots."""

        try:
            title = layout.Shapes.Title
            left, top = float(title.Left), float(title.Top)
            right, bottom = left + float(title.Width), top + float(title.Height)
            x_scale = float(presentation.PageSetup.SlideWidth) / SLIDE_WIDTH_POINTS
            y_scale = float(presentation.PageSetup.SlideHeight) / SLIDE_HEIGHT_POINTS
        except Exception:
            return ""  # no title placeholder: GRIM adds its own title
        geometry = azimuth_3x2_geometry()
        legend = geometry.master_legend
        first = legend.top * y_scale
        last = max(frame.bottom for frame in geometry.plot_frames) * y_scale
        beside = right <= legend.left * x_scale or left >= legend.right * x_scale
        if beside or bottom <= first + 1.0 or top >= last:
            return ""
        return (
            f"In the layout {name}, GRIM's legend and plots would cover part of the title box: "
            f"they start {first / POINTS_PER_INCH:.2f} in from the top, and the box reaches down to "
            f"{bottom / POINTS_PER_INCH:.2f} in. Move the box up or reduce its height in the template."
        )

    @staticmethod
    def _unwrapped_title_hint(layout: Any, name: str) -> str:
        """Say so if a layout's title would go on in one line, past the edge of its box."""

        try:
            wraps = int(layout.Shapes.Title.TextFrame.WordWrap) != MSO_FALSE
        except Exception:
            return ""  # no title placeholder: GRIM adds its own title
        return "" if wraps else (
            f"In the layout {name}, the title box doesn't wrap its text, so a long title runs past its edge. "
            "Turn on Wrap text in shape for it in the template."
        )

    @staticmethod
    def _leaves_its_shape(shape: Any) -> bool:
        """Whether text still reaches past the edges of its shape, by PowerPoint's measure."""

        try:
            text = shape.TextFrame.TextRange
            left, top = float(text.BoundLeft) - float(shape.Left), float(text.BoundTop) - float(shape.Top)
            return (min(left, top) < -0.5
                    or left + float(text.BoundWidth) > float(shape.Width) + 0.5
                    or top + float(text.BoundHeight) > float(shape.Height) + 0.5)
        except Exception:
            return False

    @staticmethod
    def _shrink_to_placeholder(shape: Any, smallest: float = 8.0) -> None:
        """Reduce the font until PowerPoint measures the text inside its shape.

        PowerPoint applies "shrink text on overflow" only while somebody types,
        so an exported title would run over the legend and plots.
        """

        try:
            frame, text = shape.TextFrame, shape.TextFrame.TextRange
            above, below = float(frame.MarginTop), float(frame.MarginBottom)
            # Text may run into the margins, but not out of the shape. How much
            # of them it can use depends on where the text is anchored.
            unused = {
                MSO_ANCHOR_TOP: above,
                MSO_ANCHOR_MIDDLE: abs(above - below),
                MSO_ANCHOR_BOTTOM: below,
            }.get(int(frame.VerticalAnchor), above + below)
            room = float(shape.Height) - unused
            size = float(text.Font.Size)
            while float(text.BoundHeight) > room + 0.5 and size > smallest:
                size = max(smallest, size - 1.0)
                text.Font.Size = size
        except Exception:
            pass  # the title is there; only its size could not be adjusted

    @classmethod
    def _add_or_fill_title(
        cls,
        slide: Any,
        box: Rect,
        text: str,
        *,
        use_layout_placeholder: bool,
        size: float,
        color: int,
    ) -> Any:
        """Fill a named layout's title placeholder without restyling it.

        PowerPoint exposes the inherited title through ``Shapes.Title``.  A
        text-only assignment preserves the layout/master font, color,
        alignment, margins, and position; only a title that overflows its
        placeholder gets a smaller size.  Layouts without a title placeholder
        retain GRIM's deterministic fallback textbox geometry.
        """

        if use_layout_placeholder:
            try:
                title_shape = slide.Shapes.Title
                cls._keep_shape_size(title_shape)
                title_shape.TextFrame.TextRange.Text = str(text)
            except Exception:
                # Some custom layouts intentionally omit a title placeholder;
                # late-bound COM raises when Shapes.Title is unavailable.
                pass
            else:
                cls._shrink_to_placeholder(title_shape)
                return title_shape
        return cls._add_text(
            slide,
            box,
            text,
            size=size,
            bold=True,
            alignment=PP_ALIGN_LEFT,
            color=color,
        )

    def _populate_presentation(
        self,
        presentation: Any,
        plan: PresentationPlan,
        rendered_images: Mapping[RenderedImageKey, Path],
        *,
        custom_layouts: Mapping[LayoutKind, Any] | None = None,
    ) -> list[int]:
        """Add the slides. Return the numbers of those whose title leaves the template's title box."""

        too_long: list[int] = []
        page_width = float(presentation.PageSetup.SlideWidth)
        page_height = float(presentation.PageSetup.SlideHeight)
        if page_width <= 0 or page_height <= 0:
            raise RuntimeError("PowerPoint returned an invalid slide size.")
        if not is_widescreen(page_width, page_height):
            raise RuntimeError(
                "The PowerPoint template must use a widescreen 16:9 "
                "slide size so the exported deck matches the GRIM preview."
            )
        for slide_index, slide_plan in enumerate(plan.slides):
            base_geometry = geometry_for_layout(slide_plan.layout)
            geometry = base_geometry.scaled_to(page_width, page_height)
            x_scale = page_width / base_geometry.width
            y_scale = page_height / base_geometry.height
            custom_layout = (custom_layouts or {}).get(slide_plan.layout)
            if custom_layout is None:
                slide = presentation.Slides.Add(
                    int(presentation.Slides.Count) + 1,
                    PP_LAYOUT_BLANK,
                )
            else:
                slide = presentation.Slides.AddSlide(
                    int(presentation.Slides.Count) + 1,
                    custom_layout,
                )
            title_size, _lines = fit_slide_title(
                slide_plan.title,
                geometry.title,
                SLIDE_TITLE_FONT_SIZE_POINTS * min(x_scale, y_scale),
            )
            title_shape = self._add_or_fill_title(
                slide,
                geometry.title,
                slide_plan.title,
                use_layout_placeholder=custom_layout is not None,
                size=title_size,
                color=_office_rgb(23, 32, 51),
            )
            if custom_layout is not None and self._leaves_its_shape(title_shape):
                too_long.append(slide_index + 1)
            for placement_index, placement in enumerate(slide_plan.plots):
                image_path = Path(rendered_images[(slide_index, placement_index)])
                if not image_path.is_file():
                    raise RuntimeError(f"Rendered plot image is missing: {image_path}")
                frame = placement.frame.scaled(x_scale, y_scale)
                picture = slide.Shapes.AddPicture(
                    str(image_path),
                    MSO_FALSE,
                    MSO_TRUE,
                    frame.left,
                    frame.top,
                    frame.width,
                    frame.height,
                )
                try:
                    picture.AlternativeText = placement.plot.title
                except Exception:
                    pass
            # The requested legend position intentionally overlaps the plot
            # frames. Add it after every plot, then explicitly bring it to the
            # front so template/COM insertion behavior cannot hide it.
            if slide_plan.master_legend:
                legend_path = Path(
                    rendered_images[(slide_index, MASTER_LEGEND_IMAGE_INDEX)]
                )
                if not legend_path.is_file():
                    raise RuntimeError(
                        f"Rendered master legend image is missing: {legend_path}"
                    )
                legend_picture = slide.Shapes.AddPicture(
                    str(legend_path),
                    MSO_FALSE,
                    MSO_TRUE,
                    geometry.master_legend.left,
                    geometry.master_legend.top,
                    geometry.master_legend.width,
                    geometry.master_legend.height,
                )
                try:
                    legend_picture.AlternativeText = "Dataset legend: " + ", ".join(
                        entry.label for entry in slide_plan.master_legend
                    )
                except Exception:
                    pass
                try:
                    legend_picture.ZOrder(MSO_BRING_TO_FRONT)
                except Exception:
                    # Insertion order already leaves the legend above plots;
                    # this accommodates restricted/fake COM implementations.
                    pass
            if slide_plan.footer:
                self._add_text(
                    slide,
                    geometry.footer,
                    slide_plan.footer,
                    size=SLIDE_FOOTER_FONT_SIZE_POINTS * min(x_scale, y_scale),
                    bold=False,
                    alignment=PP_ALIGN_LEFT,
                    color=_office_rgb(72, 86, 106),
                )
        return too_long

    def write(
        self,
        plan: PresentationPlan,
        rendered_images: Mapping[RenderedImageKey, Path],
        output_path: Path,
        *,
        template_path: Path | None = None,
        template_layouts: TemplateLayoutNames | None = None,
    ) -> tuple[str, ...]:
        """Create one PPTX and close only the presentation created by GRIM.

        Returns a warning if a title leaves the title box of the template.
        """

        with self._template_copy(template_path) as copy:
            too_long = self._write(plan, rendered_images, output_path, copy, template_layouts)
        if not too_long:
            return ()
        return (
            f"Warning: the title on slide {', '.join(map(str, too_long))} runs past the title box of the "
            "template. Shorten it, or make the box larger or turn on Wrap text in shape for it in the template.",
        )

    def _write(
        self,
        plan: PresentationPlan,
        rendered_images: Mapping[RenderedImageKey, Path],
        output_path: Path,
        template_path: Path | None,
        template_layouts: TemplateLayoutNames | None,
    ) -> list[int]:
        too_long: list[int] = []
        application = None
        presentation = None
        com_initialized = False
        operation_error: str | None = None
        close_error: str | None = None
        custom_layouts: dict[LayoutKind, Any] | None = None
        try:
            layout_names = _normalize_template_layouts(template_layouts)
            if layout_names and template_path is None:
                raise ValueError(
                    "Named PowerPoint layouts require a .pptx or .potx template."
                )
            application, com_initialized = self._new_application()
            presentation = self._open_presentation(application, template_path)
            seed_slide_count = int(presentation.Slides.Count)
            custom_layouts = self._resolve_plan_layouts(
                presentation,
                plan,
                layout_names,
            )
            too_long = self._populate_presentation(
                presentation,
                plan,
                rendered_images,
                custom_layouts=custom_layouts,
            )
            # Keep seed slides until every report slide references its custom
            # layout. PowerPoint can otherwise discard an unused layout/master
            # when its final seed slide is removed.
            self._delete_leading_slides(presentation, seed_slide_count)
            presentation.SaveAs(
                str(output_path),
                PP_SAVE_AS_OPEN_XML_PRESENTATION,
            )
        except Exception as exc:
            detail = str(exc).strip()
            operation_error = (
                f"{type(exc).__name__}: {detail}"
                if detail
                else type(exc).__name__
            )
        finally:
            custom_layouts = None
            if presentation is not None:
                # This is always GRIM's temporary report presentation. Mark it
                # saved before closing so a failed export cannot raise a modal
                # save prompt inside a user's already-running PowerPoint app.
                try:
                    presentation.Saved = MSO_TRUE
                except Exception:
                    pass
                try:
                    presentation.Close()
                except Exception as exc:
                    detail = str(exc).strip()
                    close_error = (
                        f"{type(exc).__name__}: {detail}"
                        if detail
                        else type(exc).__name__
                    )
            presentation = None
            # Never call Application.Quit(): PowerPoint can return a user's
            # existing single-instance process even after DispatchEx().
            application = None
            if com_initialized and pythoncom is not None:
                pythoncom.CoUninitialize()
        if operation_error is not None:
            message = f"PowerPoint report export failed: {operation_error}"
            if close_error is not None:
                message += (
                    ". GRIM also could not close its temporary presentation: "
                    f"{close_error}"
                )
            raise RuntimeError(message) from None
        if close_error is not None:
            raise RuntimeError(
                "PowerPoint saved the report but GRIM could not close its "
                f"temporary presentation: {close_error}"
            ) from None
        return too_long


def is_widescreen(width: float, height: float) -> bool:
    """Whether a slide has the 16:9 shape of the preview."""

    return math.isclose(width / height, SLIDE_WIDTH_POINTS / SLIDE_HEIGHT_POINTS, rel_tol=0.0, abs_tol=1.0e-3)


def _validate_export_paths(
    destination: str | os.PathLike[str],
    template_path: str | os.PathLike[str] | None,
) -> tuple[Path, Path | None]:
    output = Path(destination).expanduser().resolve()
    if output.suffix.lower() != ".pptx":
        raise ValueError("PowerPoint report output must use the .pptx extension.")
    template: Path | None = None
    if template_path is not None and str(template_path).strip():
        template = Path(template_path).expanduser().resolve()
        if template.suffix.lower() not in (".pptx", ".potx"):
            raise ValueError("PowerPoint templates must use .pptx or .potx.")
        if not template.is_file():
            raise FileNotFoundError(f"PowerPoint template does not exist: {template}")
        if template == output:
            raise ValueError("Choose an output file different from the template.")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output, template


def _when_released(action: Callable[[], Any], attempts: int = 10) -> Any:
    """Retry for a second: programs hold a file for a moment after closing it."""

    for attempt in range(attempts):
        try:
            return action()
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.1)


def _output_is_held(output: Path) -> RuntimeError:
    return RuntimeError(
        f"{output.name} can't be replaced. It is open in PowerPoint or another program, "
        "or it is read-only. Close it or choose another file name. The old report is unchanged."
    )


def _delete_folder(folder: str | os.PathLike[str]) -> bool:
    """Delete a temporary folder without raising, and return whether it is gone."""

    # PowerPoint can hold a file for a moment after closing it.
    for _attempt in range(20):
        shutil.rmtree(folder, ignore_errors=True)
        if not os.path.exists(folder):
            return True
        time.sleep(0.1)
    return False


def _output_is_not_ours(output: Path) -> RuntimeError:
    # Nobody was asked whether this file may be replaced.
    return RuntimeError(
        f"{output.name} was saved by another program during the export, so GRIM left it "
        "unchanged. Export again to replace it, or choose another file name."
    )


def _saved_state(path: Path) -> tuple[int, int] | None:
    """Return the size and time of a file, by which a later save shows, or None without one."""

    try:
        state = os.stat(path)
    except FileNotFoundError:
        return None
    return state.st_size, state.st_mtime_ns


def _publish_report(staging: Path, output: Path, *, replaces: tuple[int, int] | None) -> None:
    """Move the finished report into place, or say which of the two files is held.

    ``replaces`` is the state of the file that the user agreed to replace.
    """

    def move() -> None:
        if _saved_state(output) not in (None, replaces):
            raise FileExistsError(output)
        if replaces is not None:
            os.replace(staging, output)
        else:
            os.rename(staging, output)      # Windows refuses if the file comes only now.

    try:
        _when_released(move)
    except FileExistsError as exc:
        raise _output_is_not_ours(output) from exc
    except PermissionError as exc:
        try:
            # GRIM can delete its own new file unless another program holds it
            # or the folder doesn't allow it.
            staging.unlink()
        except PermissionError as refusal:
            # Windows: 5 is access denied, 32 and 33 are files in use.
            denied = getattr(refusal, "winerror", None) == 5
        else:
            if os.path.exists(output):
                raise _output_is_held(output) from exc
            raise
        reason = (
            f"new files in {output.parent} can't be renamed or deleted. Choose another folder."
            if denied else
            "another program, such as a virus scanner, is holding the new file. Export it again."
        )
        raise RuntimeError(
            f"{output.name} could not be saved, because {reason}"
            + (" The old report is unchanged." if os.path.exists(output) else "")
        ) from exc


def export_powerpoint_report(
    plan: PresentationPlan,
    destination: str | os.PathLike[str],
    *,
    template_path: str | os.PathLike[str] | None = None,
    template_layouts: Mapping[str, str] | None = None,
    overwrite: bool = False,
    writer: PresentationWriter | None = None,
    dpi: int = 160,
    style: PlotRenderStyle = PlotRenderStyle(),
    renderer: Callable[..., Path] = render_plot_png,
    legend_renderer: Callable[..., Path] = render_master_legend_png,
    temporary_parent: str | os.PathLike[str] | None = None,
    notes: list[str] | None = None,
) -> Path:
    """Render individual PNGs and safely publish a PPTX report.

    PowerPoint writes to a unique sibling staging file.  The requested output
    is replaced only after the writer returns and the staging file exists, so
    a failed render or COM operation leaves any previous report untouched.
    Without ``overwrite``, a file that is already there is kept. One that comes or
    changes meanwhile is always kept.
    All plot images are kept in a temporary directory and removed on success
    or failure. ``notes`` receives what the user should know about the report.
    """

    output, template = _validate_export_paths(destination, template_path)
    replaces = None
    if output.is_file():
        if not overwrite:
            raise _output_is_not_ours(output)
        # Find out before rendering. Opening the file changes nothing in it.
        try:
            _when_released(lambda: open(output, "r+b").close())
        except PermissionError as exc:
            raise _output_is_held(output) from exc
        replaces = _saved_state(output)
    layout_names = _normalize_template_layouts(template_layouts)
    if layout_names and template is None:
        raise ValueError(
            "Named PowerPoint layouts require a .pptx or .potx template."
        )
    temp_parent_path = (
        Path(temporary_parent).expanduser().resolve()
        if temporary_parent is not None
        else None
    )
    bridge: PresentationWriter = writer or PowerPointComBridge(
        temporary_parent=temp_parent_path
    )
    preflight = getattr(bridge, "preflight", None)
    if callable(preflight):
        preflight()
    if temp_parent_path is not None:
        temp_parent_path.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(
        f".{output.stem}.grim-{uuid.uuid4().hex}.tmp.pptx"
    )
    try:
        with tempfile.TemporaryDirectory(
            prefix="grim-ppt-",
            dir=str(temp_parent_path) if temp_parent_path is not None else None,
            ignore_cleanup_errors=True,
        ) as temporary_directory:
            rendered = render_plan_images(
                plan,
                Path(temporary_directory) / "plots",
                dpi=dpi,
                style=style,
                renderer=renderer,
                legend_renderer=legend_renderer,
            )
            write_kwargs: dict[str, Any] = {"template_path": template}
            if layout_names:
                write_kwargs["template_layouts"] = layout_names
            remarks = bridge.write(plan, rendered, staging, **write_kwargs)
            if not staging.is_file() or staging.stat().st_size <= 0:
                raise RuntimeError("PowerPoint did not create a valid staging presentation.")
            _publish_report(staging, output, replaces=replaces)
    except BaseException as exc:
        try:
            staging.unlink(missing_ok=True)
        except OSError:
            if isinstance(exc, Exception) and os.path.exists(staging):
                raise RuntimeError(
                    f"{(str(exc) or type(exc).__name__).rstrip('.')}. GRIM could not delete its "
                    f"temporary file {staging.name} in {staging.parent}. Delete it yourself."
                ) from exc
        raise
    if not _delete_folder(temporary_directory) and notes is not None:
        notes.append(f"Warning: GRIM could not delete its temporary folder {temporary_directory}, "
                     "which holds pictures of the plots. Delete it yourself.")
    if notes is not None:
        notes.extend(remarks or ())
    return output


def _image_export_name(value: str, *, limit: int = 64) -> str:
    """A short Windows-safe component; numbering supplies collision identity."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', str(value))
    name = re.sub(r'\s+', ' ', name).strip(' .')[:limit].rstrip(' .')
    if not name:
        return 'Untitled'
    # Device names stay reserved with an extension, including superscript digits.
    if re.fullmatch(r'CON|PRN|AUX|NUL|CLOCK\$|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³]',
                    name.split('.')[0], flags=re.IGNORECASE):
        name = '_' + name
    return name[:limit].rstrip(' .')


def _check_image_export_destination(output: Path) -> None:
    """Never follow a destination link or replace a user directory."""
    if output.is_symlink() or getattr(output, 'is_junction', lambda: False)():
        raise ValueError('Choose a new image folder, not a link to another folder.')
    if output.exists():
        raise FileExistsError(f'Image export destination must be a new folder: {output}')


def _check_image_export_path_lengths(paths: Iterable[Path]) -> None:
    """Support Windows installations without long-path filesystem opt-in."""
    if sys.platform == 'win32' and any(len(str(path).encode('utf-16-le')) // 2 >= 260 for path in paths):
        raise ValueError('Image export paths are too long for Windows. Choose a shorter destination path.')


@contextmanager
def _image_staging(output: Path) -> Iterator[Path]:
    """Yield a temporary folder beside the output, which gets that name once it is complete."""

    temporary = tempfile.TemporaryDirectory(prefix='.grim-images-', dir=output.parent)
    try:
        yield Path(temporary.name)
    except BaseException:
        temporary.cleanup()
        raise
    # Nothing is left to delete, so an error here says nothing about the images.
    with suppress(OSError):
        temporary.cleanup()


def export_report_images(
    plan: PresentationPlan,
    destination: str | os.PathLike[str],
    *,
    dpi: int = 160,
    style: PlotRenderStyle = PlotRenderStyle(),
    renderer: Callable[..., Path] = render_plot_png,
    legend_renderer: Callable[..., Path] = render_master_legend_png,
) -> Path:
    """Publish the same plot/legend PNGs as PowerPoint, without PowerPoint.

    Numbered slide folders preserve report order and the JSON manifest preserves
    the full, unsanitized captions and units. Rendering and organization finish
    in a sibling temporary directory before the complete folder is renamed into
    place. The destination must be new; existing folders/files are never replaced.
    These assets include plot/shared-legend images, not template/master artwork.
    """
    if isinstance(dpi, bool) or not isinstance(dpi, int) or dpi < 72:
        raise ValueError('Image rendering DPI must be an integer of at least 72.')
    requested = Path(os.path.abspath(Path(destination).expanduser()))
    # Resolve parents without following the destination itself: a symlink must
    # be rejected rather than silently exporting over its target.
    output = requested.parent.resolve() / requested.name
    _check_image_export_destination(output)
    kinds = {'azimuth_rect': 'Azimuth rectangular', 'azimuth_polar': 'Azimuth polar',
             'elevation': 'Elevation', 'frequency': 'Frequency',
             'cdf': 'CDF', 'exceedance': 'Exceedance', 'sector_stats': 'Sector statistics',
             'figure': 'Figure'}
    folders = [f'{index + 1:03d} {_image_export_name(slide.title, limit=36)}'
               for index, slide in enumerate(plan.slides)]
    names = [[f'{index + 1:02d} {kinds[placement.plot.kind]} - '
              f'{_image_export_name(placement.plot.title, limit=48)}.png'
              for index, placement in enumerate(slide.plots)] for slide in plan.slides]
    _check_image_export_path_lengths([output / 'manifest.json'] + [output / folder / name
        for folder, files in zip(folders, names) for name in files + ['legend.png']])
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        'schema': 'grim.report_images.v1', 'dpi': dpi,
        'slide_count': len(plan.slides), 'plot_count': plan.plot_count,
        'style': asdict(style), 'slides': [],
    }
    with _image_staging(output) as staging:
        with tempfile.TemporaryDirectory(prefix='.render-', dir=staging) as render_directory:
            # The shared renderer uses stable plot IDs in its temporary names;
            # those can be longer than the friendly published captions.
            _check_image_export_path_lengths(Path(render_directory) / name for name in
                [f'slide_{index + 1:03d}_slot_{placement.slot_index + 1}_'
                 f'{_safe_asset_name(placement.plot.plot_id)}.png'
                 for index, slide in enumerate(plan.slides) for placement in slide.plots] +
                [f'slide_{index + 1:03d}_master_legend.png' for index, slide in enumerate(plan.slides)
                 if slide.master_legend])
            rendered = render_plan_images(plan, render_directory, dpi=dpi, style=style,
                                          renderer=renderer, legend_renderer=legend_renderer)

            def copy_asset(key: RenderedImageKey, target: Path) -> None:
                source = rendered[key]
                if not source.is_file() or source.stat().st_size <= 0:
                    raise RuntimeError(f'Renderer did not create a nonempty image: {source}')
                # Custom renderers may return a preexisting asset elsewhere. Copy
                # rather than move so exporting never consumes their source file.
                shutil.copyfile(source, target)

            for slide_index, slide in enumerate(plan.slides):
                folder = folders[slide_index]
                slide_directory = staging / folder
                slide_directory.mkdir()
                slide_record: dict[str, Any] = {
                    'slide_number': slide_index + 1, 'folder': folder, 'title': slide.title,
                    'footer': slide.footer, 'layout': slide.layout, 'plots': [],
                }
                for plot_index, placement in enumerate(slide.plots):
                    plot = placement.plot
                    name = names[slide_index][plot_index]
                    copy_asset((slide_index, plot_index), slide_directory / name)
                    units = {}
                    for axis, label in (('x', plot.x_label), ('y', plot.y_label)):
                        match = re.search(r'\(([^()]*)\)\s*$', label)
                        units[axis] = match.group(1) if match else (
                            "Mixed dB" if label == "Mixed dB" else None
                        )
                    plot_record: dict[str, Any] = {
                        'plot_number': plot_index + 1, 'slot_number': placement.slot_index + 1,
                        'file': name, 'relative_path': (Path(folder) / name).as_posix(),
                        'plot_id': plot.plot_id, 'type': plot.kind, 'title': plot.title,
                        'selection_caption': plot.title,
                        'selection_captions': [caption.strip() for caption in plot.title.split('|') if caption.strip()],
                        'axis_labels': {'x': plot.x_label, 'y': plot.y_label}, 'units': units,
                        'series_labels': [series.label for series in plot.series],
                    }
                    if plot.note:
                        plot_record['note'] = plot.note
                    # Current PlotSpec carries dataset labels but no source path.
                    # Preserve explicit provenance if a caller supplies an enriched spec.
                    for key in ('source', 'source_path'):
                        value = getattr(plot, key, None)
                        if value is not None:
                            plot_record[key] = str(value)
                    slide_record['plots'].append(plot_record)
                if slide.master_legend:
                    copy_asset((slide_index, MASTER_LEGEND_IMAGE_INDEX), slide_directory / 'legend.png')
                    slide_record['legend'] = {
                        'file': 'legend.png', 'relative_path': (Path(folder) / 'legend.png').as_posix(),
                        'series_labels': [entry.label for entry in slide.master_legend],
                    }
                manifest['slides'].append(slide_record)
        (staging / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        # Recheck after rendering: another export or the user may have created
        # content while images were being generated. On Windows rename also
        # refuses an existing destination atomically at the publication step.
        _check_image_export_destination(output)
        os.rename(staging, output)
    return output


__all__ = [
    "LayoutKind",
    "DEFAULT_AZIMUTH_TEMPLATE_LAYOUT",
    "DEFAULT_FREQUENCY_TEMPLATE_LAYOUT",
    "LegendEntry",
    "MASTER_LEGEND_IMAGE_INDEX",
    "MSO_BRING_TO_FRONT",
    "PlotKind",
    "PlotPlacement",
    "PlotRenderStyle",
    "PlotSeries",
    "PlotSpec",
    "PowerPointComBridge",
    "PresentationPlan",
    "PresentationWriter",
    "Rect",
    "RenderedImageKey",
    "SLIDE_FOOTER_FONT_SIZE_POINTS",
    "SLIDE_TITLE_FONT_SIZE_POINTS",
    "SlideGeometry",
    "SlidePlan",
    "TemplateLayoutNames",
    "azimuth_3x2_geometry",
    "combine_plans",
    "export_powerpoint_report",
    "export_report_images",
    "frequency_single_geometry",
    "geometry_for_layout",
    "plan_azimuth_slides",
    "plan_figure_slide",
    "plan_frequency_slides",
    "polar_degree_ticks",
    "prefix_plot_ids",
    "render_plan_images",
    "render_master_legend_png",
    "render_plot_png",
]
