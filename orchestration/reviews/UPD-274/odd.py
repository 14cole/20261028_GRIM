"""odd.py CHECKOUT KIT [only=NAME;NAME] [rwg=FOLDER]: what "Full wave" does with meshes that are open, touch, cross or face inward.

KIT is the folder of ``bodies.py CHECKOUT KIT odd``. Says for each mesh what GRIM refuses it with, or how the result
compares with the answer: the ball's series, GHOST's can, or the same bodies in the solver of the reviews (mom.py),
which is not part of GRIM. FOLDER holds mom.py with rwg.so, built from the rwg.c beside it as mom.py says. At 1.5 GHz,
91 azimuths, elevations 0 and 20 degrees.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from known import db, kit, option, solved, tree        # reads the arguments, too

sys.path[:0] = [os.path.join(HERE, "../../checks/full_wave"),
                option.get("rwg", os.path.join(HERE, "../../cross_review/results/fifth_round/scripts/po"))]


def main():
    import numpy as np
    import bodies
    az, el, ghz = np.arange(-90.0, 91.0, 2.0), np.array([0.0, 20.0]), [1.5]
    a, e = (each.ravel() for each in np.meshgrid(az, el, indexing="ij"))
    fine = {"ball": np.broadcast_to(bodies.ball_field(0.1, 1.5), (len(a), 2)),
            "can": bodies.round_field(bodies.CAN, [1.5], a, e)[:, 0]}

    def by_mom(name):
        import mom
        triangles = bodies.odd_meshes()[name]
        r, v, h = bodies.looks_of(a, e)
        solver = mom.Mom(triangles, 1.5, threads=4)
        return solver.fields(r, v, h)

    answers = {"ball_in_ball": "ball", "can_some_faces_turned": "can", "can_inside_out": "can", "can_in_millimeters": "can",
               "can_some_triangles_twice": "can", "two_balls_apart": by_mom}
    names = option["only"].split(";") if "only" in option else list(bodies.odd_meshes())
    for name in names:
        try:
            field, record, made = solved(f"{kit}/{name}.stl", ghz, az, el, "mm" if "milli" in name else "m")
        except ValueError as exc:
            print(f"{name}: refused: {exc}", flush=True)
            continue
        mine = field[:, :, 0, :2].reshape(-1, 2)
        said = f"{name}: solved, {record['unknowns']:,} unknowns, warnings {made['warnings']}"
        answer = answers.get(name)
        if answer is not None:
            known = answer(name) if callable(answer) else fine[answer]
            off = db(mine) - db(known)
            said += (f"; against {'mom.py' if callable(answer) else 'the ' + answer}: within 1 dB {100 * np.mean(np.abs(off) < 1):.1f}%, "
                     f"most {np.abs(off).max():.2f} dB, phase up to "
                     f"{np.abs(np.degrees(np.angle(mine / known)))[db(known) > db(known).max() - 30].max():.1f} deg")
        print(said, flush=True)


if __name__ == "__main__":
    main()
