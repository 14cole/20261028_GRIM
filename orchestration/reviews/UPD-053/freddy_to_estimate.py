"""A coating from FREDDY to the estimated body: is a flat side as much weaker as the stack's own reflection says, and with its phase?

    freddy_to_estimate.py CHECKOUT

A stack on metal goes through FREDDY's solver and FREDDY's own file writer into the estimate of a box with a side of 1 x 1 m, seen square
to it. Compared with the reflection of the same layers from a transfer matrix of mine, at 33 frequencies. A file that FREDDY writes for
a stack with air behind it must be refused. A few seconds.
"""
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / "tools/GHOST"), str(root), str(root / "tools/FREDDY")]
import numpy as np

from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh
from ibc.compute import ConstantMaterial, LoadedLayer, compute_stack_impedance_many
from ibc.io import write_impedance_bundle
from tests.test_assembly_features import amplitude, box, load, write_stl

C0, ETA0 = 299792458.0, 376.730313668
GHZ = np.linspace(2.0, 18.0, 33)
folder = Path(tempfile.mkdtemp())
write_stl(folder / "box.stl", box((1.0, 1.0, 0.3)))
wrong = 0


def reflection(layers, ghz):
    """Of layers (thickness, eps, mu) or sheets (None, ohm), the first one outside, on metal, exp(+jwt)."""
    z = 0.0
    for thickness, *material in reversed(layers):
        if thickness is None:
            z = 1.0 / (1.0 / z + 1.0 / material[0])
            continue
        eps, mu = material
        inside, k = ETA0 * np.sqrt(mu / eps), 2 * np.pi * ghz * 1e9 / C0 * np.sqrt(eps * mu)
        t = 1j * np.tan(k * thickness)
        z = inside * (z + inside * t) / (inside + z * t)
    return (z - ETA0) / (z + ETA0)


def estimated(coating, name):
    estimate_body_from_mesh(folder / "box.stl", units="meters", output_grim=folder / name, frequencies_ghz=GHZ,
                            azimuths_deg=[0.0], elevations_deg=[90.0], coating=coating)
    return amplitude(load(folder / name))[0, 0]


STACKS = {
    "magnetic absorber 1.6 mm": [(1.6e-3, 12 - 1j, 1.7 - 1.3j)],
    "Salisbury screen for 9 GHz": [(None, 377.0), (8.3e-3, 1.05 - 0.002j, 1.0)],
    "foam in three steps": [(5e-3, 1.3 - 0.3j, 1.0), (5e-3, 1.8 - 0.8j, 1.0), (5e-3, 2.5 - 1.8j, 1.0)],
    "skin over absorber": [(0.8e-3, 4.4 - 0.07j, 1.0), (3e-3, 6 - 2j, 1.2 - 0.6j)],
}
metal = estimated(None, "metal.grim")
for name, layers in STACKS.items():
    stack = [LoadedLayer(0.0, False, 0.0, None, None, True, layer[1]) if layer[0] is None else
             LoadedLayer(layer[0], False, 0.0, ConstantMaterial(complex(layer[1]), complex(layer[2])), None) for layer in layers]
    impedance = compute_stack_impedance_many(list(GHZ), stack, "pec")
    path = folder / "coating.csv"
    write_impedance_bundle(path, [(f, z.real, z.imag) for f, z in zip(GHZ, impedance)])
    exact = np.array([reflection(layers, f) for f in GHZ])
    found = -estimated(path, "coated.grim")[:, :2] / metal[:, :2]                    # metal reflects with -1
    off = np.abs(found - exact[:, None]).max()
    db = 20 * np.log10(np.abs(exact))
    wrong += off > 0.03
    print(f"{'right' if off <= 0.03 else 'WRONG'} {name:28s} reflection {db.min():6.1f} to {db.max():5.1f} dB; the estimate differs by at most "
          f"{off:.4f} of metal, at the deepest frequency {20 * np.log10(np.abs(found[db.argmin()].mean())):6.1f} against {db.min():6.1f} dB")
path = folder / "air.csv"
write_impedance_bundle(path, [(f, z.real, z.imag) for f, z in zip(GHZ, compute_stack_impedance_many(list(GHZ), stack, "air"))], backing="air")
try:
    estimated(path, "air.grim")
    wrong += 1
    print("WRONG a file for air behind the stack is accepted")
except ValueError as exc:
    print(f"right a file for air behind the stack is refused: {str(exc).replace(str(folder), '')[:170]}")
print("ALL RIGHT" if not wrong else f"{wrong} WRONG")
sys.exit(bool(wrong))
