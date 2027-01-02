"""The shape in the PO Solver and Full Wave tabs, with a ring that counts the azimuth and the looks around it."""
from __future__ import annotations

import math

import numpy as np
from matplotlib.collections import CircleCollection
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyArrowPatch
from matplotlib.patheffects import withStroke
from matplotlib.transforms import IdentityTransform
from mpl_toolkits.mplot3d.art3d import Line3DCollection

from GRIM_Backend.assembly.scene_picking import on_screen
from GRIM_Backend.assembly.workspace import AssemblySceneCanvas

_NAMES = {0: "0\u00b0 (+X)", 90: "90\u00b0 (+Y)", 180: "180\u00b0", 270: "270\u00b0"}
_RADAR = {True: "#fbbf24", False: "#b45309"}    # on a dark and on a light background
_DOTS = 1.2, 7.0        # points across, the smallest and the largest


def direction(azimuth, elevation=0.0):
    """The unit vector to the radar; angles in degrees, as the solver counts them."""
    azimuth, elevation = np.radians(azimuth), np.radians(elevation)
    return np.stack(np.broadcast_arrays(
        np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth), np.sin(elevation)), axis=-1)


def _apart(values, least):
    """Of rising values the first, each that is at least this far from the one taken before, and the last."""
    taken = [0]
    while (after := max(int(np.searchsorted(values, values[taken[-1]] + least)), taken[-1] + 1)) < len(values):
        taken.append(after)
    return values[np.unique(taken + [len(values) - 1])]


class _Looks(CircleCollection):
    """A dot in the direction of each look, for axes in 3-D: those in front of the body, or behind it.

    The dots get smaller the closer they stand on average, so that the body can be seen between
    them. Of those that would still run into each other only some are drawn.
    """

    def __init__(self, center, radius, azimuths, elevations, *, front, **options):
        super().__init__([1.0], offsets=np.zeros((0, 2)), linewidth=0.0, **options)
        self._all, self._front = (center, radius, azimuths, elevations), front

    def do_3d_projection(self):
        center, radius, azimuths, elevations = self._all
        middle, *ends = on_screen(self.axes, center + radius * np.concatenate([np.zeros((1, 3)), np.eye(3)]))
        # In parallel projection the squares of the three axes on the screen add up to 2.
        points = math.sqrt(np.sum((np.array(ends) - middle)[:, :2] ** 2) / 2.0) * 72.0 / self.figure.dpi
        around = np.cos(np.radians(elevations)).max()
        if around < 0.01:
            azimuths = azimuths[:1]             # straight from above all of them are one look
        apart = [np.radians(np.ptp(each) / (len(each) - 1)) * points if len(each) > 1 else np.inf
                 for each in (azimuths, elevations)]
        apart[0] *= around
        across = float(np.clip(math.sqrt(0.9 * min(apart)), *_DOTS))
        least = math.degrees(1.8 * across / points)
        few = _apart(azimuths, least / max(around, 0.01)), _apart(elevations, least)
        seen = on_screen(self.axes, center + radius * direction(*np.meshgrid(*few)))
        self.set_offsets(seen[(seen[:, 2] < middle[2]) == self._front, :2])
        self.set_sizes([math.pi / 4.0 * across ** 2], self.figure.dpi)
        return 0.0


class LookScene(AssemblySceneCanvas):
    """A body inside a ring of azimuths, with a dot in the direction of each look that is entered,
    and an arrow that shows from where the radar looks.

    The arrow is drawn over the finished picture, so it can follow the pointer over a plot
    without drawing the body again.
    """

    def __init__(self, parent=None):
        self._ring = self._body = self._look = self._picture = None
        self._parts, self._fitted, self._camera = [], None, None
        self._looks = None                      # azimuths and elevations of the dots
        super().__init__(parent)
        self.set_orientation_vectors_visible(False)     # the rays are no line features
        self.axes.set_axis_off()                        # the ring stands for the axes
        self.setMinimumSize(360, 180)
        self.setToolTip("Drag to turn, use the wheel to zoom, double-click to fit.")
        self._arrow = FancyArrowPatch((0, 0), (1, 1), transform=None, animated=True,
                                      arrowstyle="-|>,head_length=0.5,head_width=0.22", linewidth=3.0)
        self.figure.add_artist(self._arrow)
        self.mpl_connect("draw_event", self._keep_picture)
        self.clicked.connect(lambda _x, _y, twice: twice and self.fit_visible())

    def _space_axis_texts(self):
        """There are none, as the axes are off."""

    # ---- the ring ----------------------------------------------------------

    def encircle(self):
        """Draw the ring around the body that the scene holds now."""
        self._body = self.model.bounds(visible_only=True)
        if self._body is not None:
            center, half = self._body.mean(axis=0), 0.5 * np.ptp(self._body, axis=0)
            radius = max(1.3 * max(half[:2]), 1.1 * np.hypot(*half[:2]), 1e-9)
            self._ring = center, radius, max(radius, 1.25 * half[2])
        self._draw_ring()

    def _draw_ring(self):
        for part in self._parts:
            part.remove()
        self._parts = []
        if self._ring is None:
            return
        center, radius, far = self._ring
        color, angles = self._theme["accent"], np.arange(0, 360, 15)
        reach = np.where(angles % 90 == 0, 1.08, 1.04)[:, None]
        ticks = center + radius * np.stack([direction(angles), reach * direction(angles)], axis=1)
        self._parts = [Line3DCollection(lines, colors=color, linewidths=1.6, zorder=0.5)
                       for lines in ([center + radius * direction(np.linspace(0.0, 360.0, 181))], ticks)]
        for part in self._parts:
            self.axes.add_collection3d(part, autolim=False)
        behind = self._theme["background"]
        if self._looks is not None:
            near = np.array(to_rgb(_RADAR[self._is_dark_theme]))
            # Those behind the body are fainter, and under it. Those in front are over all of it.
            for front, color, zorder in ((False, 0.5 * (near + to_rgb(behind)), 0.7), (True, near, 6.0)):
                dots = _Looks(center, far, *self._looks, front=front, color=color, zorder=zorder,
                              offset_transform=IdentityTransform())
                self.axes.add_collection3d(dots, autolim=False)
                self._parts.append(dots)
        self._parts += [
            self.axes.text(*at, name, color=self._theme["foreground"], fontsize=10, ha="center", va="center",
                           zorder=7.0, path_effects=[withStroke(linewidth=4.0, foreground=behind)])
            for at, name in zip(self._label_places(), _NAMES.values())]
        self._request_draw()

    def show_looks(self, azimuths, elevations):
        """Draw a dot for each azimuth at each elevation, as the solver counts them."""
        looks = [np.unique(np.asarray(each, float)) for each in (azimuths, elevations)]
        if not all(map(len, looks)) or np.abs(looks[1]).max() > 90.0:
            looks = None
        if (looks is None) == (self._looks is None) and (
                looks is None or all(map(np.array_equal, looks, self._looks))):
            return
        fitted = self._fitted is not None and np.allclose(self._limits(), self._fitted)
        self._looks = looks
        self._draw_ring()
        if fitted and self._ring is not None:
            self.fit_visible()                  # looks from above need more room

    def _label_places(self):
        center, radius, _far = self._ring
        return center + 1.22 * radius * direction(np.array(list(_NAMES)))

    def clear(self):
        super().clear()
        self._ring = None
        self._draw_ring()

    def apply_theme(self, palette):
        super().apply_theme(palette)
        self._draw_ring()

    # ---- the view ----------------------------------------------------------

    def fit_visible(self, **options):
        """Fit the ring and the body in the panel, as they are seen now."""
        if self._ring is None:
            super().fit_visible(**options)
            return
        # The view is of a cube about the ring, or higher or lower if the looks are. Its size follows
        # from what is seen of them all.
        center, radius, far = self._ring
        middle = center.copy()
        if self._looks is not None:
            heights = np.append(far * np.sin(np.radians(self._looks[1])), self._body[:, 2] - center[2])
            middle[2] += 0.5 * (min(heights.min(), 0.0) + max(heights.max(), 0.0))
        self.fit_bounds(np.stack([middle - radius, middle + radius]), padding_fraction=0.0)
        corners = np.stack(np.meshgrid(*self._body.T, indexing="ij"), axis=-1).reshape(-1, 3)
        # Half a label's height or width is about 30 points.
        room = np.maximum(self.figure.bbox.size - 60.0 * self.figure.dpi / 72.0 * np.array([1.6, 0.6]), 20.0)
        places = [self._label_places(), corners, center + radius * direction(np.arange(0, 360, 15))]
        if self._looks is not None:
            some = [each[np.linspace(0, len(each) - 1, min(len(each), 73)).astype(int)] for each in self._looks]
            places.append((center + far * direction(*np.meshgrid(*some))).reshape(-1, 3))
        seen = on_screen(self.axes, np.concatenate([middle[None], *places]))[:, :2]
        size = 2.0 * np.max(np.abs(seen[1:] - seen[0]) / room)
        self._set_limits(middle[:, None] + size * (self._limits() - middle[:, None]))
        self._fitted = self._limits()
        self._request_draw()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._fitted is not None and np.allclose(self._limits(), self._fitted):
            self.fit_visible()                  # as long as nobody has zoomed

    # ---- the arrow ---------------------------------------------------------

    def point_from(self, look):
        """Show this look, (azimuth, elevation), with an arrow; none for None."""
        if look != self._look:
            self._look = look
            if self._picture is None:
                self.draw_idle()
            else:
                self.restore_region(self._picture)
                self._draw_arrow()
                self.blit(self.figure.bbox)

    def _keep_picture(self, _event):
        self._picture = self.copy_from_bbox(self.figure.bbox)
        self._draw_arrow()

    def _draw_arrow(self):
        if self._look is None or self._ring is None:
            return
        center, _radius, far = self._ring
        tail, tip = on_screen(self.axes, center + far * np.array([[1.0], [0.5]]) * direction(*self._look))[:, :2]
        self._arrow.set_positions(tail, tip)
        self._arrow.set_mutation_scale(24.0)
        self._arrow.set_color(_RADAR[self._is_dark_theme])
        self.figure.draw_artist(self._arrow)
