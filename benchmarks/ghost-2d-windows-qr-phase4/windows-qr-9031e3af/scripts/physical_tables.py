"""Tables for the independent reference and refinement studies."""

from rollup import fmt, save
from tables import read_table


def report():
    doc = [
        "# Continuum and mesh comparisons",
        "",
        "[Interpretation](../PHYSICS.md) · [Physical study method](../METHOD.md#physical-reference-scope) · [Series](../results/physics/series.csv) · [Polygon trials](../results/physics/polygon.csv) · [Square boundary](../results/physics/refinement.csv)",
        "",
        "## Independent cylinder values",
        "",
        "The material inside the coating is PEC. The two radii are 40 and 50 mm. The frequency is 1 GHz. Complex amplitude uses the same convention as the projected solver output. The width is in metres. Spread compares angular truncations 18, 24, 32 and 40.",
        "",
        "| Material | Pol | Real | Imaginary | Width | Relative spread |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in read_table("physics/series"):
        doc.append(
            f"| {r['case']} | {r['pol']} | {fmt(r['real'], 12)} | {fmt(r['imag'], 12)} | {fmt(r['sigma_m'], 11)} | {fmt(r['relative_spread'])} |"
        )
    doc.extend(
        [
            "",
            "## Square refinement",
            "",
            "Here the reference is the 960-subdivision solution. Each row uses a fresh LU for the same material and physical boundary. All gaps are relative to a field or width peak except for L₂. The previous gap uses the immediately preceding size in the table, normalized by the current peak. The reported order uses three successively doubled grids.",
            "",
            "| Pol | Per side | Unknowns | Max complex | L₂ | Max width | Previous gap | Order |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in read_table("physics/refinement"):
        doc.append(
            f"| {r['pol']} | {r['per_side']} | {int(r['n']):,} | {fmt(r['peak_vs_finest'], 5)} | {fmt(r['l2_vs_finest'], 5)} | {fmt(r['width_vs_finest'], 5)} | {fmt(r['previous_gap'], 5)} | {fmt(r['doubling_order'], 4)} |"
        )
    doc.extend(
        [
            "",
            "## Polygonal circles",
            "",
            "Each row covers 361 directions. The fields and widths use the exact circular solution as the reference. The maximum phase deviation uses degrees and the principal phase difference. Observed order compares maximum complex errors after doubling the side count for that variant. The columns marked peak and RMS use absolute complex error divided by the analytical field magnitude.",
        ]
    )
    last = None
    for r in read_table("physics/polygon"):
        pair = r["case"], r["pol"]
        if pair != last:
            last = pair
            doc.extend(
                [
                    "",
                    "### " + " · ".join(pair),
                    "",
                    "| Sides | Unknowns | Variant | Backend | Peak | Angle | RMS | Max width | Max phase | Order |",
                    "|---:|---:|---|---|---:|---:|---:|---:|---:|---:|",
                ]
            )
        doc.append(
            f"| {r['m']} | {int(r['n']):,} | {r['variant']} | {r['backend']} | {fmt(r['relative_complex_max'], 6)} | {r['worst_angle']}° | {fmt(r['relative_complex_rms'], 6)} | {fmt(r['relative_width_max'], 6)} | {fmt(r['degree_error_max'], 5)}° | {fmt(r['phase_order'], 4)} |"
        )
    save("physics", doc)


if __name__ == "__main__":
    report()
