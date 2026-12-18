"""Recompute a physical-error witness from stored binary64 inputs using Decimal."""

from decimal import Decimal as D
from decimal import localcontext

from tables import OUT, read_table


def evidence(row, columns, precision):
    def pair(a, prefix):
        return tuple(D.from_float(float(a[prefix + t])) for t in ("_re", "_im"))

    def magnitude(z):
        return (z[0] * z[0] + z[1] * z[1]).sqrt()

    with localcontext() as ctx:
        ctx.prec = precision
        re, im = pair(row, "target")
        m = D(0)
        bn = D(0)
        xn = D(0)
        for j, c in enumerate(columns):
            assert j == int(c["index"])
            ar, ai = pair(c, "a")
            x, y = pair(c, "x")
            re -= ar * x - ai * y
            im -= ar * y + ai * x
            bn = max(bn, magnitude(pair(c, "b")))
            xn = max(xn, magnitude((x, y)))
            m += magnitude(pair(c, "norm"))
        assert len(columns) == int(row["n"])
        assert pair(row, "target") == pair(columns[int(row["peak_row"])], "b")
        assert abs(m - D.from_float(float(row["matrix_inf"]))) <= m * D("2e-12")
        den = m * xn + bn
        assert abs(den - D.from_float(float(row["den"]))) <= den * D("2e-12")
        value = magnitude((re, im)) / den
        return dict(
            precision=precision,
            numerator=str(magnitude((re, im))),
            denominator=str(den),
            physical=str(value),
            above_limit=value > D("1e-12"),
        )


def replay(folder=OUT, show=True):
    values = []
    for r in read_table("row_check/identity", folder):
        cols = list(read_table("row_check/" + r["run"], folder))
        estimates = [evidence(r, cols, p) for p in (56, 80)]
        assert abs(D(estimates[0]["physical"]) - D(estimates[1]["physical"])) < D("1e-44")
        assert estimates[0]["above_limit"] == estimates[1]["above_limit"]
        if show:
            print(
                r["run"],
                "row",
                r["peak_row"],
                "P at 80 digits",
                format(D(estimates[1]["physical"]), ".15E"),
            )
        values.extend(dict(run=r["run"], **v) for v in estimates)
    return values


if __name__ == "__main__":
    replay()
