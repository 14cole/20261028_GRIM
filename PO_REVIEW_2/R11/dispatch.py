"""Replay each >1% radius error through the PO wrapper with its skin labels."""
from shapes import HERE, csv, fixture, np, m


def replay():
    with (HERE/'shapes.csv').open() as f:
        cases = [row for row in csv.DictReader(f) if row["radius_error_pct"]
                 and abs(float(row["radius_error_pct"]))>1]
    with (HERE/'dispatch.csv').open("w") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow("case actual_mm extracted_mm radius_error_pct axis_error_deg".split())
        for row in cases:
            i = int(row["case"])
            tri, _, rotation, shift, info = fixture(i)
            xyz = tri @ rotation.T + shift
            if info["binary32"]:
                xyz = xyz.astype("f4").astype(float)
            body = m._round_body_of(m.MeshShape(m.to_axis_frame(xyz)), "m", None)
            radius = np.max(body.outline[:,0])
            err = 100*(radius/info["radius_m"]-1)
            np.testing.assert_allclose(err, float(row["radius_error_pct"]), atol=1e-9,rtol=0)
            w.writerow([i,1000*info['radius_m'],1000*radius,err,row['axis_error_deg']])
    print('Replayed',len(cases),'outlines through PO dispatch.')


if __name__=='__main__':
    replay()
