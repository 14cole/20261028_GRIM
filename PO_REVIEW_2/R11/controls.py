"""Isolate a wrong outline and a missing tip edge without computing scattering."""
from shapes import HERE, np, m, csv, fixture, Rotation
from unittest.mock import patch


def profiles():
    t, _, _, _, info = fixture(52)
    r, length = info["radius_m"], info["length_m"]
    with (HERE/"profiles.csv").open("w", newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["case","rotation_about_y_deg","radius_m","station_m","true_max_m","mesh_faces"])
        for deg in [0,1,5,10,15,22.5]:
            p = t @ Rotation.from_euler("y", deg, degrees=True).as_matrix().T
            shape = m.MeshShape(m.to_axis_frame(p))
            body = m._round_body_of(shape,"m",None)
            assert abs(body.axis[2]) > .999999
            for dist, station in body.outline:
                w.writerow([52,deg,dist,body.foot[2]+station*body.axis[2],r,len(p)])
            print("Profile",deg,body.outline[:,0].max()/r,flush=True)


def slivers():
    t, tips, _, _, info = fixture(39)
    with (HERE/"sliver.csv").open("w", newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["case","normal_treatment","tip_id","true_turn_deg","computed_turn_deg",
                    "min_facet_altitude_mm","threshold_mm","recognized"])
        for label, threshold in [("stock",m._NARROW_STRIP),("diagnostic",0.)]:
            with patch.object(m, "_NARROW_STRIP", threshold):
                shape = m.MeshShape(m.to_axis_frame(t))
            for i, pair in enumerate(m.to_axis_frame(tips)):
                incident = np.all(np.any(np.linalg.norm(
                    shape.triangles[:,:,None]-pair, axis=3)<1e-10,axis=1),axis=1)
                assert incident.sum() == 2
                def angle(vec):
                    a,b = vec[incident]
                    return np.degrees(np.arccos(np.clip(a@b/(np.linalg.norm(a)*np.linalg.norm(b)),-1.,1.)))
                face = shape.triangles[incident]
                height = 2*shape.area[incident]/np.linalg.norm(face-np.roll(face,1,axis=1),axis=2).max(axis=1)
                edge = np.min([np.abs(shape.edges-v).max(axis=(1,2)).min() for v in (pair,pair[::-1])])
                w.writerow([39,label,i,angle(shape.area_normals),angle(shape.normals),
                            height.min()*1e3,threshold*shape.extent*1e3,int(edge<1e-10)])


def repeat():
    from laws import fields, db
    t = fixture(39)[0]
    rot = Rotation.from_euler("z", 33, degrees=True).as_matrix()
    with (HERE/"repeat.csv").open("w", newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["case","mode","az_deg","el_deg","GHz","pol","bounces","extent_m","pieces",
                    "traced","tubes","dBsm","delta_dB"])
        ref = {}
        for mode, p, az in [("base",t,79.5),("mirror",t*[-1,1,1],100.5),("turn",t@rot.T,112.5)]:
            shape = m.MeshShape(m.to_axis_frame(p))
            b = m.MeshBody(shape)
            tubes = len(b._bounces.corners)
            for treatment in ("auto","one"):
                if treatment == "one":
                    b._bounces = None
                z = db(fields(b, np.array([az])))[0,-1]
                if mode == "base":
                    ref[treatment] = z
                for j, pol in enumerate(("VV","HH")):
                    w.writerow([39, mode, az, 13, 10, pol, treatment, shape.extent,
                                len(b._corners),len(b._traced),tubes if treatment=="auto" else 0,
                                z[j],z[j]-ref[treatment][j]])


if __name__ == "__main__":
    profiles()
    slivers()
    repeat()
