"""ties_trial.py: a trial change to Joints._covered of UPD-235, in memory only. Where solids lie flat against each other, a ray that leaves one solid meets the next one in the same place, and either of the two may be reported.
use() asks at such a place whether a closed solid ends there, seen from behind (no farther off than flat triangles stand off the curve they stand for)."""
import numpy as np
def use(joints):
    real, met, dot = joints.Joints._covered, joints.met, joints._dot
    def covered(self, points, into, normals, rise, part):
        on, way = real(self, points, into, normals, rise, part); shape = self.shape
        for line in (normals, -normals, into, -into):
            left = np.flatnonzero(~on)
            if not len(left): break
            face, far = self.occluder.nearest(points[left], line[left], self.occluder.bias, self.cancel_check); front = np.flatnonzero((face >= 0) & (dot(line[left], shape.normals[face]) < 0.0)); left = left[front]
            if not len(left): continue
            there = points[left]+far[front, None]*line[left]
            _, found = met(there, line[left], np.full(len(left), self.lift), self.occluder, shape.normals, shape.sag, self.cancel_check, (part[left], shape.part)); alike = found[0]
            on[left] = (alike >= 0) & shape.closed[alike]
        return on, way
    joints.Joints._covered = covered
