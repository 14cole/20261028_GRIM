"""Check that the tab's automatic outline retains the entire conducting cavity."""
import csv

from rays import surface, SHAPES, m, rb, HERE, np


def run():
    with (HERE/"profiles.csv").open("w") as handle:
        w=csv.writer(handle,lineterminator="\n")
        w.writerow("shape sides recognized axis_alignment center_offset_mm max_profile_error_mm detected_sides".split())
        for name,profile in SHAPES.items():
            for sides in (40,80):
                shape=surface(name,sides)
                body=rb.find_round_body(shape.triangles,shape.skin)
                if body is None:
                    w.writerow([name,sides,0,"","","",""])
                    continue
                expected=m.to_axis_frame([1.,0.,0.])
                alignment=body.axis @ expected
                center=1000*(body.foot @ expected)
                line,_=rb.simplified(body.outline,body.skin,1e-7)
                line=line*1000
                line[:,1]=line[:,1]*alignment+center
                if alignment<0:
                    line=line[::-1]
                radial_offset=1000*np.linalg.norm(body.foot-(body.foot @ expected)*expected)
                error=np.abs(line-np.asarray(profile)).max() if len(line)==len(profile) else "length mismatch"
                w.writerow([name,sides,1,alignment,radial_offset,error,body.sides])


if __name__=="__main__":
    run()
