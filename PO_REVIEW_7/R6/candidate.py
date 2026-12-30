"""Create a trial and a reviewable diff in a NEW scratch directory, without editing any checkout."""
from pathlib import Path
import difflib,hashlib,subprocess,sys

REV='41aabfea436872bfef0e7a5c8cd0489cd7363c6a'
REPO=Path(__file__).resolve().parents[2]
FOLDER=Path('GRIM_Backend/po/calculation')


def once(s,old,new):
    assert s.count(old)==1,(old,s.count(old))
    return s.replace(old,new)

def contacts(s):
    s=once(s,'        self.touch = shape.part_count > 1','''        self.touch = shape.part_count > 1
        if self.touch:
            # A scattering normal may already have been smoothed across a crease.
            self._plane_normal = shape.area_normals / np.maximum(shape.area[:, None], 1e-300)''')
    s=once(s,'            foot[some[on]], gap[some[on]] = start[on], off[on]', '''            # The normal confirmation distance can extend past a thin lip.
            failed = np.flatnonzero(~on)
            if len(failed):
                retry = some[failed]
                inside = start[failed] + 5e-7 * self.shape.extent
                ok, sep = self._covered(points[retry] + inside[:, None] * into[retry], into[retry],
                                        normals[retry], rise[retry], part[retry])
                on[failed], off[failed] = ok, sep
            foot[some[on]] = np.where(start[on] <= self.level, 0.0, start[on])
            gap[some[on]] = off[on]''')
    s=once(s,'return np.where((part >= 0.0) & (part <= 1.0), along + part * (ahead - along), np.nan)',
           '''portion = np.where((part >= 0.0) & (part <= 1.0), part, np.nan)
                return along + portion * (ahead - along)''')
    s=once(s,'place >= self.level, place, np.nan','place >= -1e-11 * shape.extent, np.maximum(place, 0.0), np.nan')
    for name in ('normals','into'):
        s=once(s,f'_dot({name}[point], shape.normals[face])',f'_dot({name}[point], self._plane_normal[face])')
    return once(s,'rise, self.occluder, shape.normals, shape.sag,','rise, self.occluder, self._plane_normal, shape.sag,')


def bounces(s):
    s=once(s,'        found = np.zeros(len(corners), bool)','''        # Include the same boundary in the spatial search and the exact distance test.
        limit = radius + 64 * np.finfo(float).eps * self.shape.extent
        found = np.zeros(len(corners), bool)''')
    s=once(s,'triangles_near(middle, radius, cancel_check)','triangles_near(middle, limit, cancel_check)')
    s=once(s,'away <= radius[piece] ** 2','away <= limit[piece] ** 2')
    s=once(s,'        bend = 0.5 * np.abs(','''        # The two stored vectors share one vertex. Include their difference when
        # choosing a subdivision so a change of starting vertex gives the same test.
        def sides(x):
            return np.concatenate((x, x[:, 1:2] - x[:, 0:1]), axis=1)

        edges, slopes, changes = map(sides, (steps, turns, change))
        bend = 0.5 * np.abs(''')
    for a,b in [('nsj,nsj->ns", steps, turns','nsj,nsj->ns", edges, slopes'),
                ('nsj,nsj->ns", steps, change','nsj,nsj->ns", edges, changes'),
                ('nsj,nj->ns", turns, plane','nsj,nj->ns", slopes, plane')]:
        s=once(s,a,b)
    return s


def metal(s):
    return once(s,'        sides = np.where(metal, _METAL, self.impedance)','''        # The grazing lookup depends on which of the two faces are metal at
        # this frequency. Keep columns with different face states independent.
        patterns, which = np.unique(metal, axis=1, return_inverse=True)
        if patterns.shape[1] > 1:
            for i in range(patterns.shape[1]):
                cols = which.ravel() == i
                group = CoatedEdges(angles, self.impedance[:, cols], cancel_check)
                if i == 0:
                    self.step, self.angles = group.step, group.angles
                    self.table = np.empty(group.table.shape[:2] + (metal.shape[1], 2), complex)
                self.table[:, :, cols] = group.table
            return
        sides = np.where(metal, _METAL, self.impedance)''')


def make(target):
    target.mkdir(parents=True,exist_ok=False)
    cmd=['git','-C',str(REPO),'archive',REV,'GRIM_Backend','tools/GHOST']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        subprocess.run(['tar','-xf','-','-C',str(target)],stdin=proc.stdout,check=True)
        assert proc.wait()==0
    patch=[]
    for name,transform in [('joints.py',contacts),('mesh_estimate.py',bounces),('coated_skin.py',metal)]:
        rel=FOLDER/name
        path=target/rel
        raw=path.read_bytes()
        assert b'\r' not in raw.replace(b'\r\n',b'')
        old=path.read_text(encoding='utf-8')
        new=transform(old)
        compile(new,str(path),'exec')
        sep='\r\n' if b'\r\n' in raw else '\n'
        data=new.replace('\n',sep).encode()
        patch.extend(difflib.unified_diff(raw.decode().splitlines(True),data.decode().splitlines(True),
                                         'a/'+str(rel),'b/'+str(rel)))
        path.write_bytes(data)
    raw=''.join(patch).encode()
    (target/'candidate.patch').write_bytes(raw)
    print('Generated trial and patch in',target,hashlib.sha256(raw).hexdigest())

if __name__=='__main__':
    make(Path(sys.argv[1]).resolve())
