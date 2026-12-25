"""Where the rays of the radar go on a body, from bounce to bounce, to look at.

The estimate from a mesh follows tubes of rays from every lit piece of the skin
(``mesh_estimate``). This follows single rays of a flat, even beam in the same way:
they turn at the same smooth normals, start from the same height above the skin,
and end where a tube would.
"""
import math
from typing import NamedTuple

import numpy as np

from ghost_backend.assembly.fields import radar_frame_basis
from ghost_backend.assembly.mesh_estimate import MAX_BOUNCES, MeshShape
from ghost_backend.geometry.frames import CAD2AXIS, to_axis_frame

# About how many rays of the beam are followed.
_RAYS = 4000


class RayPaths(NamedTuple):
    """The rays of a beam that hit the body, in the CAD axes and units of its mesh."""

    bounces: np.ndarray     # how often each ray bounces
    points: np.ndarray      # (ray, bounce, 3), where it does; not a number after its last one
    leaving: np.ndarray     # its direction after the last bounce; zero if it ends there
    toward: np.ndarray      # unit vector to the radar

    def share(self, bounces):
        """What part of the rays bounces this often, or more often."""
        return float(np.mean(self.bounces >= bounces)) if len(self.bounces) else 0.0


class RayView:
    """One body, ready to follow the rays of any look."""

    def __init__(self, mesh_cad, *, flip_normals=False, cancel_check=None):
        from ghost_backend.geometry.occlusion import Occluder

        self.shape = MeshShape(to_axis_frame(np.array(mesh_cad, float)),
                               flip_normals=flip_normals, cancel_check=cancel_check)
        self._occluder = Occluder(self.shape.triangles)
        self._lift = max(10.0 * self._occluder.bias, 1e-7 * self.shape.extent)
        self._occluder.prepare_acceleration(cancel_check)

    def _normal(self, face, point):
        """Unit normals of the smooth skin at these points of the triangles ``face``."""
        corners = self.shape.triangles[face] - point[:, None]
        share = np.einsum("nij,nj->ni", np.cross(
            np.roll(corners, -1, axis=1), np.roll(corners, 1, axis=1)), self.shape.normals[face])
        share = np.clip(share / (2.0 * self.shape.area[face])[:, None], 0.0, 1.0)
        normal = np.einsum("ni,nij->nj", share, self.shape.corner_normals[face])
        return normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-300)[:, None]

    def _land(self, start, ray, cancel_check):
        """Which of these rays leave, which land on the outer side of the skin, on which
        triangle, and where."""
        hit, reach = self._occluder.nearest(start, ray, self._occluder.bias, cancel_check)
        on = np.flatnonzero(hit >= 0)
        on = on[np.einsum("ij,ij->i", ray[on], self.shape.normals[hit[on]]) < -1e-6]
        return np.flatnonzero(hit < 0), on, hit[on], start[on] + reach[on, None] * ray[on]

    def _beam(self, look, count):
        """Starting points of about ``count`` rays, evenly over what the radar sees."""
        corners = self.shape.triangles.reshape(-1, 3)
        across = np.linalg.svd(look[None])[2][1:]
        low, high = (corners @ across.T).min(axis=0), (corners @ across.T).max(axis=0)
        step = max(math.sqrt(np.prod(high - low) / count), (high - low).max() / count)
        # Off the middle of the body, where rays would run along its joints.
        at = [np.arange(one + 0.37 * step, two, step) for one, two in zip(low, high)]
        grid = np.stack(np.meshgrid(*at), axis=-1).reshape(-1, 2)
        return grid @ across + ((corners @ look).max() + 0.1 * self.shape.extent) * look

    def paths(self, azimuth_deg, elevation_deg, nose_azimuth_deg=0.0, *, rays=_RAYS,
              cancel_check=None):
        """Follow a beam of the radar at this look. The left side is 90 degrees after the nose."""
        look = radar_frame_basis([azimuth_deg], [elevation_deg], nose_azimuth_deg)[0][0]
        start = self._beam(look, rays)
        ray = np.tile(-look, (len(start), 1))
        _, on, face, point = self._land(start, ray, cancel_check)
        ray, going = ray[on], np.arange(len(on))
        count, leaving = np.zeros(len(on), int), np.zeros((len(on), 3))
        points = []
        while len(going) and len(points) < MAX_BOUNCES:
            points.append(np.full((len(count), 3), np.nan))
            points[-1][going] = point @ CAD2AXIS
            count[going] += 1
            normal = self._normal(face, point)
            ray = ray - 2.0 * np.einsum("ij,ij->i", ray, normal)[:, None] * normal
            out = np.einsum("ij,ij->i", ray, self.shape.normals[face]) > 1e-6
            going, ray = going[out], ray[out]
            gone, on, face, point = self._land(
                (point + self._lift * self.shape.normals[face])[out], ray, cancel_check)
            leaving[going[gone]] = ray[gone] @ CAD2AXIS
            going, ray = going[on], ray[on]
        points = np.stack(points, axis=1) if points else np.zeros((0, 0, 3))
        return RayPaths(count, points, leaving, look @ CAD2AXIS)
