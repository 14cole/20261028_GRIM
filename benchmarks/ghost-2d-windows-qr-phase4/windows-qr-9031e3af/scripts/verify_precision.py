"""Re-evaluate scaled refinement probes on the archived binary64 vectors."""

from decimal import Decimal, localcontext

from tables import read_table
from trace_checks import z
from verify import close
from verify_reference import inner, number, pack, subtract


def norm(x):
    u, v = pack(x)
    return (u * u + v * v).sqrt()


def check_precision():
    records = list(read_table("refinement/probes"))
    assert len(records) == 7
    cols = {(r["run"], r["angle"]): r for r in read_table("columns/dense640-lu") if r["pol"] == "HH"}
    with localcontext() as ctx:
        ctx.prec = 85
        for r in records:
            source = cols[r["run"], r["angle"]]
            close(r["original"], source["equilibrated"])
            close(r["original_retained"], source["retained_e"])
            close(r["denominator"], source["e_den"])
            raw = list(read_table("refinement/" + r["tag"]))
            assert len(raw) == int(r["n"])
            assert [int(v["index"]) for v in raw] == list(range(len(raw)))

            def vector(k):
                return [z(v, k) for v in raw]

            def scalar(k):
                return [Decimal.from_float(float(v[k])) for v in raw]

            row, x, b, res, ret = map(vector, ("row", "x", "b", "r", "retained"))
            dr, dc = scalar("Drow"), scalar("Dcol")
            assert min(dr) > 0 and min(dc) > 0

            def total(values):
                return sum(norm(y) / a for y, a in zip(values, dr, strict=True))

            d = Decimal.from_float(float(r["norm"])) * sum(
                norm(y) * c for y, c in zip(x, dc, strict=True)
            ) + total(b)
            close(d, r["denominator"])
            ratios = [norm(y) / a / d for y, a in zip(res, dr, strict=True)]
            close(sum(ratios), r["compensated"])
            close(max(ratios), r["peak_row"])
            close(total(ret) / d, r["retained"])
            close(total([y - u for y, u in zip(res, ret, strict=True)]) / d, r["operator"])
            close(sum(u for u, t in zip(ratios, b, strict=True) if t == 0), r["inactive"])
            assert sum(y == 0 for y in b) == int(r["zero_rows"])
            hit = int(r["row_index"])
            assert ratios.index(max(ratios)) == hit
            expected = number(subtract(pack(b[hit]), inner(row, x)))
            assert norm(expected - res[hit]) / d / dr[hit] < Decimal("1e-27")
            ordered = sorted(ratios, reverse=True)
            count = int(r["rows_for_half"])
            assert sum(ordered[: count - 1]) < sum(ratios) / 2 <= sum(ordered[:count])
    print("Checked all scaled sums and the dominant row in seven P1 mesh probes.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    check_precision()
