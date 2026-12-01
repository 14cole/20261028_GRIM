"""Exact error of every far interaction list of an assembled hierarchical operator (all rows, all columns)."""
import numpy as np
import ghost_backend.compressed.hmatrix as hm
import nested


def check(targets, rec):
    first = targets[0]; oracle = first.oracle if len(targets) == 1 else None
    import ghost_backend.compressed.hmatrix as h
    saved = nested._PHASE[0]; nested._PHASE[0] = "exhaustive_not_charged"; rec.setdefault("phases", {})
    nested.RECORDS[-1].setdefault("phases", {})
    oracle = CHECK_ORACLE[0]; fetch = hm._Fetcher(oracle, first.order, lambda: None); out = []
    limit = [hm.OPERATOR_ERROR_LIMIT * t.operator_norm for t in targets]
    for ti, target in enumerate(targets): target._x_rows = np.zeros(target.n)
    for index, row0 in enumerate(first.far + first.dense_far):
        a, b = row0.start, row0.stop; columns = row0.columns; exact = fetch(np.arange(a, b), columns); entry = dict(cluster=int(row0.row), m=b - a, w=len(columns), level=int(first.tree.level[row0.row]))
        for ti, target in enumerate(targets):
            blk = next(r for r in target.far + target.dense_far if r.row == row0.row); err = abs(exact[ti] - blk.values()); rows = err.sum(axis=1)
            target._x_rows[a:b] += rows
            entry[f"t{ti}"] = dict(worst_row_over_limit=float(rows.max() / limit[ti]), mean_row_over_limit=float(rows.mean() / limit[ti]), rank=blk.rank,
                                   fro_rel=float(np.linalg.norm(err) / max(np.linalg.norm(exact[ti]), 1e-300)))
        out.append(entry)
    worst = [float(t._x_rows.max() / l) for t, l in zip(targets, limit)]
    bad = [e["cluster"] for e in out if max(e[f"t{ti}"]["worst_row_over_limit"] for ti in range(len(targets))) > 1]
    rec["exhaustive"] = dict(lists=out, summary=dict(worst_total_row_error_over_limit=worst, bad_lists=len(bad), lists=len(out),
                             worst_list_over_limit=max((max(e[f"t{ti}"]["worst_row_over_limit"] for ti in range(len(targets))) for e in out), default=0.0)))
    rec["phases"].pop("exhaustive_not_charged", None); nested._PHASE[0] = saved


CHECK_ORACLE = [None]
