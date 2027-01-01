"""po_few_sides.py CHECKOUT codex|cruciform: PO at 3 GHz from drawings with 12, 16, 24 and 48 flat sides against the full-wave reference, looks above -40 dBsm."""
import struct, sys, tempfile, time
from pathlib import Path
import numpy as np
tree = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]; HERE = Path(__file__).resolve().parent
R = HERE / "references"
def main():
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    from GRIM_Backend.datasets.grid import RcsGrid
    name = sys.argv[2]; folder = Path(tempfile.mkdtemp()); db = lambda f: 20 * np.log10(np.abs(f) + 1e-30)
    right = db(np.load(R / f"{name}_3.npz")["F"].reshape(4, 181, 2)[:, ::2]) + 10 * np.log10(4 * np.pi); up = right >= -40
    for sides in (12, 16, 24, 48):
        t = np.load(HERE / (f"drawings/few_sides/{name}_{sides}.npy" if sides < 48 else f"drawings/cad_{name}.npy")) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]); mesh = folder / "a.stl"
        rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); rows["v"] = t
        mesh.write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
        said = estimate_body_from_mesh(str(mesh), units="meters", output_grim=str(folder / "a.grim"), frequencies_ghz=[3.], azimuths_deg=list(np.arange(-90., 91., 2)), elevations_deg=[0., 10., 20., 30.])
        level = db(np.transpose(np.asarray(RcsGrid.load(said["output"]).rcs)[::-1, :, 0, :2], (1, 0, 2))); off = np.abs(level - right)
        print(f"PO {name}, {sides} sides: within 3 dB of full wave {100 * np.mean(off[up] < 3):.1f}%, within 1 dB {100 * np.mean(off[up] < 1):.1f}%, mean error {off[up].mean():.2f} dB", flush=True)
if __name__ == "__main__": main()
