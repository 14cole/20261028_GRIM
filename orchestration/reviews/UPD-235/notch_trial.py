"""notch_trial.py: a trial for rear_notch.py, in memory only. `import notch_trial; notch_trial.apply(joints)` with GRIM's module joints.
Where the skin of another solid goes on parallel over a step, the edge of this solid counts as none. But that skin may end within the same tenth of a wavelength, at an edge of its own; that edge in turn takes this solid's face for its continuation, and both are lost.
Here such a pair counts as one edge between the two outer faces, half from each side. For one frequency at a time: it looks as far as the longest wavelength reaches."""
import inspect, textwrap
import numpy as np

def apply(joints):
    def go_on(self, edges, short, skins, foot, gap, into, reach):
        shape, far = self.shape, reach.max(); new = []
        for side, skin in enumerate(skins):
            edge, face, normal, turn, share = (np.array(x) for x in (skin.edge, skin.face, skin.normal, skin.turn, skin.share))
            for i in np.flatnonzero(skin.level & ~skin.edge & np.isfinite(foot[:, side]) & (foot[:, side] <= far) & (foot[:, side] > self.level) & (skin.face >= 0)):
                begins = short.middle[i]+gap[i, side]*short.faces[i, side]+foot[i, side]*into[i, side]
                some = np.flatnonzero((edges.part == shape.part[skin.face[i]]) & ~edges.free & (np.abs(edges.along @ short.along[i]) > .95))
                away = begins-edges.middle[some]; along = np.einsum('ij,ij->i', away, edges.along[some]); off = np.linalg.norm(away-along[:, None]*edges.along[some], axis=1); some, off = (x[(np.abs(along) <= .5*edges.length[some]+self.level) & (off <= far) & (off > self.level)] for x in (some, off))
                if not len(some): continue
                best = some[np.argsort(off)]; mine = edges.faces[best] @ skin.normal[i]
                for j, m in zip(best, mine):
                    if m.max() < .9: continue
                    other = 1-int(m.argmax()); edge[i], face[i], normal[i], turn[i], share[i] = True, edges.face[j, other], edges.faces[j, other], edges.angle[j]-np.pi, .5; break
            new.append(skin._replace(edge=edge, face=face, normal=normal, turn=turn, share=share))
        return new
    source = textwrap.dedent(inspect.getsource(joints.Joints.as_one)); old = "over = foot[:, :, None] <= reach\n"; assert source.count(old) == 1
    scope = dict(vars(joints)); exec(source.replace(old, "skins = self.go_on(edges, short, skins, foot, gap, into, reach)\n    "+old), scope); joints.Joints.go_on, joints.Joints.as_one = go_on, scope['as_one']
