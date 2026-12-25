"""The shape in the PO solver tab, with a ring that counts the azimuth around it."""
from __future__ import annotations

import numpy as np
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Line3DCollection

from GRIM_Backend.assembly.scene_picking import on_screen
from GRIM_Backend.assembly.workspace import AssemblySceneCanvas

_NAMES = {0: "0\u00b0 (+X)", 90: "90\u00b0 (+Y)", 180: "180\u00b0", 270: "270\u00b0"}
_ARROW = {True: "#fbbf24", False: "#b45309"}    # on a dark and on a light background


def direction(azimuth, elevation=0.0):
    """The unit vector to the radar; angles in degrees, as the solver counts them."""
    azimuth, elevation = np.radians(azimuth), np.radians(elevation)
    return np.stack(np.broadcast_arrays(
        np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth), np.sin(elevation)), axis=-1)


class LookScene(AssemblySceneCanvas):
    """A body inside a ring of azimuths, and an arrow that shows from where the radar looks.

    The arrow is drawn over the finished picture, so it can follow the pointer over a plot
    without drawing the body again.
    """

    def __init__(self, parent=None):
        self._ring = self._body = self._look = self._picture = None
        self._parts, self._fitted, self._camera = [], None, None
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
        center, radius, _far = self._ring
        color, angles = self._theme["accent"], np.arange(0, 360, 15)
        reach = np.where(angles % 90 == 0, 1.08, 1.04)[:, None]
        ticks = center + radius * np.stack([direction(angles), reach * direction(angles)], axis=1)
        self._parts = [Line3DCollection(lines, colors=color, linewidths=1.6, zorder=0.5)
                       for lines in ([center + radius * direction(np.linspace(0.0, 360.0, 181))], ticks)]
        for part in self._parts:
            self.axes.add_collection3d(part, autolim=False)
        self._parts += [
            self.axes.text(*at, name, color=self._theme["foreground"], fontsize=10, ha="center", va="center")
            for at, name in zip(self._label_places(), _NAMES.values())]
        self._request_draw()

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
        # The view is of a cube about the ring. Its size follows from what is seen of both.
        center, radius, _far = self._ring
        self.fit_bounds(np.stack([center - radius, center + radius]), padding_fraction=0.0)
        corners = np.stack(np.meshgrid(*self._body.T, indexing="ij"), axis=-1).reshape(-1, 3)
        # Half a label's height or width is about 30 points.
        room = np.maximum(self.figure.bbox.size - 60.0 * self.figure.dpi / 72.0 * np.array([1.6, 0.6]), 20.0)
        seen = on_screen(self.axes, np.concatenate([
            self._label_places(), corners, center + radius * direction(np.arange(0, 360, 15))]))[:, :2]
        size = np.max(np.ptp(seen, axis=0) / room)
        self._set_limits(center[:, None] + size * (self._limits() - center[:, None]))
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
        self._arrow.set_color(_ARROW[self._is_dark_theme])
        self.figure.draw_artist(self._arrow)
