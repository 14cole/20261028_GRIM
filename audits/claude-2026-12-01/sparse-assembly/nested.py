"""Nested skeleton construction of shipping's hierarchical operator (research; main is not edited).

`install(mode)` monkeypatches ghost_backend.compressed.hmatrix:
  mode "shipping": shipping's own `_assemble`, with coefficient and panel-pair counters by phase.
  mode "nested":   near blocks, sample rows, block format, tolerances and gates are shipping's; the far interaction
                   lists are built from nested row/column skeletons, so only skeleton-sized blocks are evaluated
                   above the leaves.  Lists that fail the check against shipping's exact sample rows are rebuilt by
                   shipping's cross approximation (charged as "fallback").
Every assembly appends a record to RECORDS.  NESTED_* environment variables set the constants."""
import math, os, threading, time
import numpy as np
import scipy.linalg as la
import ghost_backend.compressed.hmatrix as hm
from ghost_backend.execution.metrics import timed_stage

G_LEAF = int(os.environ.get("NESTED_G_LEAF", 40))        # representative unknowns taken from each leaf partner
G_ANC = int(os.environ.get("NESTED_G_ANC", 96))          # representative unknowns kept for the ancestors' far field
DELTA = float(os.environ.get("NESTED_DELTA", 0.5))       # skeleton threshold, in units of the per-entry tolerance
VERIFY = float(os.environ.get("NESTED_VERIFY", 4.0))     # a sampled row may miss its list tolerance by this factor
FAULT = os.environ.get("NESTED_FAULT", "")               # fault injection: "<list index>:<kind>:<size>"
RECORDS, _PHASE, _LOCK, _INC = [], ["near"], threading.Lock(), [None]
_shipping_assemble, _shipping_sample, _shipping_call = hm._assemble, hm._sample, hm._Fetcher.__call__


# ---- counters ------------------------------------------------------------------------------------------------
def _incidence(oracle, coordinates):
    """Sparse unknown -> panel incidence, from coordinates (an unknown touches the panels of its node)."""
    from scipy.sparse import csr_matrix
    src = getattr(oracle, "oracles", [oracle])[0]; mesh = getattr(src, "mesh", None)
    if mesh is None: return None
    key = lambda p: (round(float(p[0]), 10), round(float(p[1]), 10)); at = {}
    for e, el in enumerate(mesh.elements):
        for i in el.node_ids: at.setdefault(key(mesh.nodes[i].xy), set()).add(e)
    rows, cols = [], []
    for d, p in enumerate(coordinates):
        for e in at.get(key(p), ()): rows.append(d); cols.append(e)
    return csr_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(coordinates), len(mesh.elements)))


def _panels(ids):
    return len(np.unique(_INC[0][ids].indices)) if _INC[0] is not None else 0


def _counted(self, rows, cols):
    out = _shipping_call(self, rows, cols)
    rows, cols = np.asarray(rows, np.int64), np.asarray(cols, np.int64)
    pairs = _panels(self.order[rows]) * _panels(self.order[cols]) if len(rows) and len(cols) else 0
    with _LOCK:
        s = RECORDS[-1]["phases"].setdefault(_PHASE[0], dict(coefficients=0, queries=0, panel_pairs=0, seconds=0.0))
        s["coefficients"] += len(rows) * len(cols); s["queries"] += 1; s["panel_pairs"] += pairs
    return out


def _phase(name):
    now = time.perf_counter(); rec = RECORDS[-1]
    with _LOCK:
        rec["phases"].setdefault(_PHASE[0], dict(coefficients=0, queries=0, panel_pairs=0, seconds=0.0))["seconds"] += now - rec["_t"]
        rec["_t"] = now; _PHASE[0] = name


def _begin(oracle, targets, mode):
    RECORDS.append(dict(mode=mode, unknowns=targets[0].n, leaf=targets[0].leaf, phases={}, _t=time.perf_counter()))
    _PHASE[0] = "near"; _INC[0] = _incidence(oracle, targets[0].coordinates)
    import exhaustive; exhaustive.CHECK_ORACLE[0] = oracle


def _end(targets):
    _phase("done"); rec = RECORDS[-1]; t = targets[0]
    rec.update(evaluated=sum(p["coefficients"] for p in rec["phases"].values()), panel_pairs=sum(p["panel_pairs"] for p in rec["phases"].values()),
               sampled_row_error=[float(x.sampled_row_error) for x in targets], scaled_sampled_row_error=[float(x.scaled_sampled_row_error) for x in targets],
               lists=len(t.far), dense_lists=t.dense_far_rows, max_rank=max([r.rank for r in t.far] or [0]),
               mean_rank=float(np.mean([r.rank for r in t.far])) if t.far else 0.0, far_bytes=[int(sum(r.nbytes for r in x.far)) for x in targets],
               near_bytes=[int(sum(r.nbytes for r in x.near + x.dense_far)) for x in targets])
    hook = HOOK[0]
    if hook is not None: hook(targets, rec)
    rec.pop("_t", None); rec["phases"].pop("done", None)


HOOK = [None]


def _sample_marked(oracle, targets, count):
    _phase("sample"); _shipping_sample(oracle, targets, count); _phase("far")


# ---- candidate -----------------------------------------------------------------------------------------------
def _row_id(stacked, threshold):
    """Row skeleton of `stacked` (c x p): selected local rows and T with stacked ~ T @ stacked[selected]."""
    c = stacked.shape[0]
    if not stacked.size: return np.arange(c), np.eye(c, dtype=complex)
    _, r, piv = la.qr(stacked.conj().T, mode="economic", pivoting=True, check_finite=False)
    d = abs(np.diag(r)); rank = int(np.count_nonzero(d > threshold)); rank = max(rank, 1)
    T = np.zeros((c, rank), complex); T[piv[:rank], np.arange(rank)] = 1
    if rank < c and rank <= r.shape[0]:
        T[piv[rank:]] = la.solve_triangular(r[:rank, :rank], r[:rank, rank:], check_finite=False).conj().T
    return piv[:rank], T


@timed_stage("hmatrix_assembly")
def _assemble_nested(oracle, targets):
    _begin(oracle, targets, "nested")
    first = targets[0]; tree, order, n, checkpoint = first.tree, first.order, first.n, first.checkpoint
    far, near = tree.partition(first.eta); statistics = dict(queries=0, coefficients=0)
    def count(q): statistics["queries"] += q[0]; statistics["coefficients"] += q[1]
    for target in targets:
        target.near, target.far, target.dense_far = [], [], []; target.dense_far_rows = 0
        target._reserve(target.coordinates.nbytes + target.radius.nbytes + sum(a.nbytes for a in vars(target.tree).values() if isinstance(a, np.ndarray)) + 64 * n)
    # ---- near blocks: as shipping -------------------------------------------------------------------------
    plans = []
    for k in sorted(near, key=lambda c: tree.start[c]):
        a, b = int(tree.start[k]), int(tree.stop[k]); ranges = hm._ranges(tree, near[k]); columns = hm._range_ids(ranges)
        for target in targets: target._reserve(16 * (b - a) * len(columns) + 8 * len(columns) + 8 * (len(ranges) + 1))
        plans.append((k, a, b, ranges, columns))
    def exact(plan, check):
        k, a, b, ranges, columns = plan; rows = np.arange(a, b); fetch = hm._Fetcher(oracle, order, check, tail_rows=rows)
        values = fetch(rows, columns); return values, fetch.tails, (fetch.calls, fetch.entries)
    for target in targets: target.near_tail = np.zeros(n)
    def store_near(index, result):
        k, a, b, ranges, _ = plans[index]; values, tails, queries = result
        for target, value, tail in zip(targets, values, tails):
            target.near.append(hm.BlockRow(k, a, b, ranges, value, None, 0)); target.near_tail[a:b] += tail
        count(queries)
    hm._run([lambda check, p=p: exact(p, check) for p in plans], store_near, checkpoint)
    near_entries = statistics["coefficients"]
    _phase("sample"); _shipping_sample(oracle, targets, count); _phase("far_basis")
    scales = [t.compression_norm for t in targets]
    if not all(s > 0 for s in scales): raise hm.HMatrixRejected("Sampled operator rows vanish.")
    unit = [t.tolerance * s for t, s in zip(targets, scales)]            # one tolerance unit per target (scaled coefficients)

    # ---- nested skeletons, deepest level first -----------------------------------------------------------------
    nc = len(tree.start); parent = np.full(nc, -1)
    for k in range(nc):
        for c in (tree.left[k], tree.right[k]):
            if c >= 0: parent[c] = k
    depth = tree.level; has_far = np.zeros(nc, bool)
    for k in np.argsort(depth): has_far[k] = (k in far) or (parent[k] >= 0 and has_far[parent[k]])
    levels = sorted({int(depth[k]) for k in range(nc) if has_far[k]}, reverse=True); nlev = max(1, len(levels))
    Rsk, Csk, U, V = {}, {}, {}, {}
    span = lambda k: np.arange(int(tree.start[k]), int(tree.stop[k]))
    def front(s, sk, L):
        if depth[s] > L and s in sk: return sk[s]
        if tree.left[s] < 0: return span(s)
        return np.concatenate([front(tree.left[s], sk, L), front(tree.right[s], sk, L)])
    def pick(ids, g): return ids if len(ids) <= g else ids[hm._spread(g, len(ids))]
    def representatives(t, sk, L, boost):
        own = [front(s, sk, L) for s in far.get(t, [])]
        own = [pick(x, G_LEAF * boost) if tree.left[s] < 0 else x for x, s in zip(own, far.get(t, []))]
        anc, a = [], parent[t]
        while a >= 0:
            anc += [pick(front(s, sk, L), 4 * G_ANC * boost) for s in far.get(a, [])]; a = parent[a]
        anc = pick(np.concatenate(anc), G_ANC * boost) if anc else np.empty(0, np.int64)
        return np.unique(np.concatenate(own + [anc])).astype(np.int64)
    def scaled(fetch, rows, cols):
        values = fetch(rows, cols)
        for target, value in zip(targets, values): value *= target.compression_rows[rows, None]; value *= target.compression_columns[None, cols]
        return values
    enrichments = [0]
    def skeleton(t, check):
        L = int(depth[t]); leaf = tree.left[t] < 0; fetch = hm._Fetcher(oracle, order, check); out = []
        for side, sk, other in (("row", Rsk, Csk), ("col", Csk, Rsk)):
            cand = span(t) if leaf else np.concatenate([sk[tree.left[t]], sk[tree.right[t]]]); boost = 1
            while True:
                rep = representatives(t, other, L, boost)
                blocks = scaled(fetch, cand, rep) if side == "row" else [v.T for v in scaled(fetch, rep, cand)]
                stacked = np.hstack([b / u for b, u in zip(blocks, unit)])
                sel, T = _row_id(stacked, DELTA * nlev * math.sqrt(stacked.size) / n)
                if len(sel) < len(cand) and len(sel) > 0.6 * len(rep) and boost < 64:
                    boost *= 2; enrichments[0] += 1; continue      # the representatives may not span the far field
                break
            out.append((cand[sel], T))
        return out, (fetch.calls, fetch.entries)
    def expand(t, T, basis):
        if tree.left[t] < 0: return T
        l, r = basis[tree.left[t]], basis[tree.right[t]]
        return np.vstack([l @ T[:l.shape[1]], r @ T[l.shape[1]:]])
    fault = FAULT.split(":") if FAULT else None; built = [0]; fallbacks = []
    def aca(k, check, guess):
        a, b = int(tree.start[k]), int(tree.stop[k]); ranges = hm._ranges(tree, far[k]); columns = hm._range_ids(ranges); m, w = b - a, len(columns)
        tol = [u * math.sqrt(m / w) for u in unit]; fetch = hm._Fetcher(oracle, order, check)
        def normalized(rows, cols): return [v.T for v in scaled(fetch, rows, cols)]
        factors, _ = hm.cross_approximation(lambda c: normalized(np.arange(a, b), columns[c]), lambda r: normalized(a + r, columns), (w, m), tol, guess,
                                            np.random.default_rng((first.seed, int(k))))
        return [(np.ascontiguousarray(ut.T), np.ascontiguousarray(vt.T)) for vt, ut in factors], fetch
    def couple(t, check):
        a, b = int(tree.start[t]), int(tree.stop[t]); partners = far[t]; ranges = hm._ranges(tree, partners); columns = hm._range_ids(ranges); m, w = b - a, len(columns)
        fetch = hm._Fetcher(oracle, order, check); cols = np.concatenate([Csk[s] for s in partners])
        blocks = scaled(fetch, Rsk[t], cols); offs = np.r_[0, np.cumsum([len(Csk[s]) for s in partners])]
        tol = [u * math.sqrt(m / w) for u in unit]; pairs, bad = [], False
        for ti, (target, block) in enumerate(zip(targets, blocks)):
            v = np.hstack([block[:, offs[i]:offs[i + 1]] @ V[s].T for i, s in enumerate(partners)])
            u, v = hm.recompress(U[t], v, tol[ti] / 2)
            if fault and int(fault[0]) == built[0]:
                # Inject an error of Frobenius size fault[2] list tolerances on fault[1] rows ("all" or a count); stored dense.
                rng = np.random.default_rng(7); size = float(fault[2]) * tol[ti]; e = np.zeros((m, w), complex)
                rows = np.arange(m) if fault[1] == "all" else rng.choice(m, max(1, int(fault[1])), replace=False)
                e[rows] = rng.standard_normal((len(rows), w)) * size / math.sqrt(len(rows) * w)
                hit = target.sample_rows[(target.sample_rows >= a) & (target.sample_rows < b)]
                RECORDS[-1].setdefault("fault", []).append(dict(cluster=int(t), m=m, w=w, rows=len(rows), size_in_tolerances=float(fault[2]),
                    sampled_rows_in_list=len(hit), sampled_rows_hit=int(np.isin(hit - a, rows).sum())))
                pairs.append(("dense", u @ v + e)); continue
            pairs.append((u, v))
            rows = target.sample_rows[(target.sample_rows >= a) & (target.sample_rows < b)]
            if len(rows):
                idx = np.searchsorted(target.sample_rows, rows)
                exact_rows = target.sample_values[idx][:, columns] * target.compression_columns[None, columns] * target.compression_rows[rows, None]
                err = np.sum(abs(exact_rows - u[rows - a] @ v), axis=1)
                bad |= bool(np.any(err > VERIFY * unit[ti]))
        built[0] += 1
        return pairs, bad, (fetch.calls, fetch.entries)
    def finish(t, pairs, fetch_for_dense, check):
        a, b = int(tree.start[t]), int(tree.stop[t]); ranges = hm._ranges(tree, far[t]); columns = hm._range_ids(ranges); m, w = b - a, len(columns); rows_out, dense = [], None
        for ti, (target, (u, v)) in enumerate(zip(targets, pairs)):
            if isinstance(u, str):                                    # injected fault: stored dense, unscaled
                value = v / target.compression_rows[a:b, None] / target.compression_columns[None, columns]
                rows_out.append(hm.BlockRow(t, a, b, ranges, np.ascontiguousarray(value), None, 2)); continue
            u = u / target.compression_rows[a:b, None]; v = v / target.compression_columns[None, columns]
            if u.shape[1] * (m + w) >= m * w:
                if dense is None: dense = fetch_for_dense(np.arange(a, b), columns)
                u, v = dense[ti], None
            rows_out.append(hm.BlockRow(t, a, b, ranges, np.ascontiguousarray(u), None if v is None else np.ascontiguousarray(v), 1 if v is not None else 2))
        return rows_out
    for L in levels:
        checkpoint(); _phase("far_basis"); clusters = sorted((k for k in range(nc) if has_far[k] and depth[k] == L), key=lambda c: tree.start[c]); results = {}
        def store(index, result):
            (rsel, Tr), (csel, Tc) = result[0]; t = clusters[index]; results[t] = (rsel, Tr, csel, Tc); count(result[1])
        hm._run([lambda check, t=t: skeleton(t, check) for t in clusters], store, checkpoint)
        for t in clusters:
            rsel, Tr, csel, Tc = results[t]; U[t] = expand(t, Tr, U); V[t] = expand(t, Tc, V)
        for t in clusters: Rsk[t], Csk[t] = results[t][0], results[t][2]
        for t in clusters:                                            # children are no longer needed
            for c in (tree.left[t], tree.right[t]):
                if c >= 0: U.pop(c, None); V.pop(c, None)
        _phase("far_coupling"); lists = [t for t in clusters if t in far]; coupled = {}
        def store_c(index, result): coupled[lists[index]] = result; count(result[2])
        hm._run([lambda check, t=t: couple(t, check) for t in lists], store_c, checkpoint)
        _phase("fallback")
        for t in lists:
            pairs, bad, _ = coupled[t]; fetch = hm._Fetcher(oracle, order, checkpoint)
            if bad:
                fallbacks.append(int(t)); pairs, f2 = aca(t, checkpoint, max(p[0].shape[1] for p in pairs if not isinstance(p[0], str))); count((f2.calls, f2.entries))
            rows_out = finish(t, pairs, fetch, checkpoint); count((fetch.calls, fetch.entries))
            sizes = [row.nbytes for row in rows_out]; first.ledger.reserve(sum(sizes))
            for target, row, size in zip(targets, rows_out, sizes):
                target.bytes += size
                if row.v is None: target.dense_far_rows += 1
                (target.far if row.v is not None else target.dense_far).append(row)
    RECORDS[-1].update(fallback_lists=fallbacks, enrichments=enrichments[0], constants=dict(G_LEAF=G_LEAF, G_ANC=G_ANC, DELTA=DELTA, VERIFY=VERIFY),
                       skeleton_sizes=dict(row_max=max((len(v) for v in Rsk.values()), default=0), col_max=max((len(v) for v in Csk.values()), default=0)))
    for target in targets:
        target.fetch_calls, target.fetch_entries = statistics["queries"], statistics["coefficients"]; target.shared_query_targets = len(targets)
        target._index(); target._norms(); target._validate(); target._evidence(near_entries)
    _end(targets)


def _assemble_shipping_timed(oracle, targets):
    _begin(oracle, targets, "shipping"); _shipping_assemble(oracle, targets); _end(targets)      # shipping's function is already a timed stage


def install(mode):
    hm._Fetcher.__call__ = _counted
    if mode == "shipping": hm._sample = _sample_marked; hm._assemble = _assemble_shipping_timed
    elif mode == "nested": hm._assemble = _assemble_nested
    else: raise ValueError(mode)
