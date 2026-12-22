# Candidate diff against the frozen assembly experiment

```diff
--- a/compressed/factor.py
+++ b/compressed/factor.py
@@ -195,12 +195,17 @@
         x=self.factor.apply(b,solve=True,trans=trans)
         previous=np.inf
         for step in range(10):
-            self.checkpoint();residual=b-self.a.matmul(x,trans)
+            self.checkpoint()
+            residual = self.a.matmul(x, trans)
+            if getattr(self.a, '_owns_product', False):
+                np.subtract(b, residual, out=residual)
+            else:
+                residual = b - residual
             errors,_=self._backward_errors(x,b,residual,trans)
             bad=~np.isfinite(errors)|(errors>REFINEMENT_BACKWARD_ERROR)
             if not np.any(bad):
                 self.event['max_refinements']=max(self.event['max_refinements'],step)
-                return x,-residual
+                return x, np.negative(residual, out=residual)
             if step >= 3 and self._upgrade_preconditioner():
                 self.event['max_refinements']=max(self.event['max_refinements'],step)
                 # Restart against the same operator/RHS; the attempted flag
@@ -209,7 +214,12 @@
                 return self._refine(b, trans)
             worst=float(np.max(errors))
             if step==9 or not np.isfinite(worst) or step>1 and worst>previous*1.2:break
-            previous=worst;x[:,bad]+=self.factor.apply(residual[:,bad],solve=True,trans=trans)
+            previous = worst
+            if np.all(bad) and getattr(self.a, '_owns_product', False):
+                x += self.factor.apply(residual, solve=True, trans=trans)
+            else:
+                x[:, bad] += self.factor.apply(residual[:, bad], solve=True, trans=trans)
+            del residual
             self.event['refinement_steps']+=1
         self.event['gmres_columns']+=int(np.sum(bad))
         columns=np.flatnonzero(bad)
--- a/compressed/hmatrix.py
+++ b/compressed/hmatrix.py
@@ -128,6 +128,10 @@

 class HMatrixRejected(HierarchicalRejected):
     pass
+
+
+class TransmissionCorrectionRejected(HMatrixRejected):
+    """The retained transmission equations still fail after correction."""


 class SheetCorrectionRejected(HMatrixRejected):
@@ -829,7 +833,8 @@
 def _fit_scales(target):
     """Additional weights apply only during approximation, never validation."""
     rows, cols = target.compression_rows, target.compression_columns
-    if not target.tree.weighted:
+    protect = getattr(target, '_protect_rows', False) and not target.tree.weighted
+    if not (target.tree.weighted or protect):
         return rows, cols

     row_peak, col_peak = np.zeros(target.n), np.zeros(target.n)
@@ -843,8 +848,18 @@
             magnitude *= cols[None, columns]
             magnitude *= rows[section, None]
             row_peak[section] = np.maximum(row_peak[section], magnitude.max(axis=1))
-            col_peak[columns] = np.maximum(col_peak[columns], magnitude.max(axis=0))
+            if not protect:
+                col_peak[columns] = np.maximum(col_peak[columns], magnitude.max(axis=0))
             del magnitude
+    if protect:
+        # Amplify only during the proxy fit. Cap the dynamic range and
+        # leave unobserved rows and the physical operator untouched.
+        weights = np.ones_like(row_peak)
+        positive = row_peak > 0
+        maximum = row_peak.max()
+        if maximum > 0:
+            weights[positive] = maximum / np.maximum(row_peak[positive], maximum / 512.)
+        return rows * weights, cols
     return rows * _fit_multiplier(row_peak), cols * _fit_multiplier(col_peak)


@@ -893,6 +908,10 @@
     far, near = tree.partition(first.eta)
     from ghost_backend.compressed import nested
     try:
+        # Proxy expansion does not implement the optional cross-fit
+        # projection. Preserve the requested verification from the outset.
+        if verify:
+            raise nested.Unsupported('projection requested')
         plan = nested.Plan(oracle, targets)
         far, near = plan.far, plan.near
     except nested.Unsupported:
@@ -906,7 +925,9 @@
         target.dense_far_rows = target.direct_svd_lists = 0
         # A tighter rebuild changes both the operator and its equilibration.
         target._sheet_scaling = None
-        if getattr(target.oracle, 'kind', None) == 'sheet_dielectric':
+        target._protect_rows = (plan is not None and _multiple_transmitting_interfaces(
+            getattr(target.oracle, 'layout', None)))
+        if target._protect_rows or getattr(target.oracle, 'kind', None) == 'sheet_dielectric':
             target._reserve(SHEET_SCALING_BYTES_PER_DOF*n)
         # Count all persistent numeric geometry, near-tail and norm vectors.
         # Tree order/position alias the operator's fields and are counted once.
@@ -1600,6 +1621,8 @@
     def close(self):
         pass

+    _owns_product = True
+
     def matmul(self, b, trans=0):
         if trans not in (0, 1, 2):
             raise ValueError('Invalid transpose mode')
@@ -1611,7 +1634,8 @@
         if trans == 0 and b.dtype == np.complex128 and b.flags.c_contiguous:
             # Each worker already gathers columns. Compose the two index
             # arrays instead of materializing a full permuted input batch.
-            out = self._forward(b, self.order)
+            out = self._forward(b, self.order, scatter=True)
+            return out[:, 0] if vector else out
         else:
             x = np.ascontiguousarray(b[self.order], dtype=complex)
             out = self.matmul_positions(x, trans)
@@ -1619,13 +1643,14 @@
         result = np.empty_like(out); result[self.order] = out
         return result[:, 0] if vector else result

-    def _forward(self, x, order):
+    def _forward(self, x, order, scatter=False):
         out = np.zeros((self.n, x.shape[1]), complex)
         def visit(row):
             columns = row.columns if order is None else order[row.columns]
             gathered = x[columns]
             value = row.u @ gathered if row.v is None else row.u @ (row.v @ gathered)
-            out[row.start:row.stop] += value
+            section = slice(row.start, row.stop)
+            out[order[section] if scatter else section] += value
         self._passes(visit)
         return out

@@ -1853,7 +1878,7 @@
         total = np.empty(self.n); total[self.order] = sums
         scale = np.where(scale > 0, scale, 1.)
         result = row, scale, float(np.max(total/scale))
-        if getattr(self.oracle, 'kind', None) == 'sheet_dielectric':
+        if getattr(self, '_protect_rows', False) or getattr(self.oracle, 'kind', None) == 'sheet_dielectric':
             self._sheet_scaling = result
         return result

--- a/compressed/hmatrix_factor.py
+++ b/compressed/hmatrix_factor.py
@@ -21,7 +21,7 @@
 from ghost_backend.compressed.factor import (CompressedFactor, SOLVE_BACKWARD_ERROR_LIMIT,
                                              CONDITION_PROBE_BACKWARD_ERROR_LIMIT)
 from ghost_backend.compressed.hmatrix import (
-    HMatrixRejected, SheetCorrectionRejected, DENSE_FALLBACK_LIMIT as HMATRIX_DENSE_FALLBACK_LIMIT,
+    HMatrixRejected, SheetCorrectionRejected, TransmissionCorrectionRejected, DENSE_FALLBACK_LIMIT as HMATRIX_DENSE_FALLBACK_LIMIT,
 )
 from ghost_backend.execution.metrics import timed_stage
 from ghost_backend.linalg.workspace import equilibrated_backward_errors
@@ -273,6 +273,27 @@
         scaled = np.max(abs(residual)*rows[sample_rows, None], axis=0)/scaled_denominator
         return np.maximum(physical, scaled)

+    def _transmission_refine(self, x, b, residual):
+        # The generic retained-system norm is the same as for sheets.
+        # This cannot see errors in the fitted coefficients themselves.
+        before = float(np.max(self._sheet_errors(x, b, residual)))
+        if not np.isfinite(before):
+            raise TransmissionCorrectionRejected('Nonfinite transmission residual.')
+        after = before
+        if before > SOLVE_BACKWARD_ERROR_LIMIT:
+            self.checkpoint()
+            x -= self.factor.apply(residual, solve=True, trans=0)
+            np.subtract(self.a.matmul(x), b, out=residual)
+            errors, sampled = self.reconstruction_errors(x, b, residual)
+            after = float(np.max(errors))
+            if not np.isfinite(after) or after > SOLVE_BACKWARD_ERROR_LIMIT:
+                raise TransmissionCorrectionRejected('Transmission correction failed its backward error checks.')
+            self.event['max_sampled_backward_error'] = max(
+                self.event['max_sampled_backward_error'], float(np.max(sampled)))
+            key = 'transmission_corrected_columns'
+            self.event[key] = self.event.get(key, 0) + x.shape[1]
+        self.event['max_backward_error'] = max(self.event['max_backward_error'], after)
+
     def reconstruction_errors(self, x, b, residual):
         """Check physical, scaled and exact-row errors on every reconstructed column."""
         # Exact sample products gather x in tree order. Limit that gather to
@@ -288,7 +309,8 @@
             scaled, _ = self._backward_errors(x_block, b_block, residual_block, 0)
             sampled[cols] = self.sampled_errors(x_block, b_block)
             errors[cols] = np.maximum(np.maximum(physical, scaled), sampled[cols])
-            if getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric':
+            if (getattr(self.a, '_protect_rows', False)
+                    or getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric'):
                 equilibrated = equilibrated_backward_errors(x_block, b_block, residual_block, self.a.equilibrate())
                 errors[cols] = np.maximum(errors[cols], equilibrated)
         return errors, sampled
@@ -368,6 +390,8 @@
         x, residual = self.inverse(b, return_residual=True)
         if getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric':
             self._sheet_refine(x, b, residual)
+        elif getattr(self.a, '_protect_rows', False):
+            self._transmission_refine(x, b, residual)
         from ghost_backend.compressed.preconditioner_hints import remember
         remember(self)
         self.relative_residual = self.relative_errors(x, b, residual)
--- a/compressed/nested.py
+++ b/compressed/nested.py
@@ -517,6 +517,16 @@
     build()
     lists = sorted(far, key=lambda c: (-tree.level[c], tree.start[c]))
     where = [np.isin(order, special) if len(special) else None for _, special in plan.media]
+    ranks = [[len(b.skeleton[c]) for c in used] for b in unique]
+    # A transfer requires all descendant spans, but only directly
+    # coupled clusters need their skeleton and interpolation core.
+    for basis, wanted in ((R, set(far)), (C, {b for ids in far.values() for b in ids})):
+        basis.waves = None
+        basis.terms.clear()
+        for c in set(basis.core).difference(wanted):
+            del basis.core[c], basis.skeleton[c]
+    plan.waves = plan.media = None
+    from collections import deque
     def couple(a, check):
         a0, a1 = int(tree.start[a]), int(tree.stop[a])
         ranges = _ranges(tree, far[a])
@@ -526,18 +536,23 @@
         fetch = _Fetcher(oracle, order, check)
         I = R.skeleton[a]
         J = np.concatenate([C.skeleton[b] for b in far[a]])
-        for t, d in enumerate(fetch(I, J)):
+        pending = deque(fetch(I, J))
+        for t in range(len(targets)):
+            d = pending.popleft()
             rs, cs = fit_scales[t]
             d *= rs[I, None]
             d *= cs[None, J]
             core = R.core[a] @ d
+            del d
             parts, at = [], 0
             for b in far[a]:
                 n = len(C.skeleton[b])
                 parts.append(core[:, at:at+n] @ C.core[b].T)
                 at += n
             core = np.hstack(parts)
+            del parts
             u, sigma, vh = la.svd(core, full_matrices=False, check_finite=False)
+            del core
             tail = np.hypot.accumulate(sigma[::-1])[::-1]
             limit = targets[t].tolerance*scales[t]*math.sqrt(m/w)*svd_fraction*TRUNC
             rank = int(np.count_nonzero(tail > limit))
@@ -547,6 +562,7 @@
                 n, size = C.width(b), tree.size(b)
                 right[:, to:to+size] = C.expand(b, vh[:rank, at:at+n].T).T
                 at += n; to += size
+            del u, vh
             if where[t] is not None and where[t][columns].any():
                 extra = np.flatnonzero(where[t][columns])
                 exact = fetch(np.arange(a0, a1), columns[extra])[t]*rs[a0:a1, None]*cs[None, columns[extra]]
@@ -572,7 +588,6 @@
             partner_spool.store_far(rows[1])
         count((queries[0], queries[1]))
     timed_stage('nested_couplings')(_run)([lambda check, a=a: couple(a, check) for a in lists], store, checkpoint)
-    ranks = [[len(b.skeleton[c]) for c in used] for b in unique]
     for b in unique:
         b.skeleton, b.span, b.core = {}, {}, {}
     plan.waves = plan.media = None
--- a/compressed/runtime.py
+++ b/compressed/runtime.py
@@ -242,7 +242,11 @@
                 budget=hmatrix_storage_budget(),checkpoint=checkpoint),None
         return hmatrix.HMatrixOperator(oracle,xy,hmatrix.support_radius(mesh,xy),
             budget=hmatrix_storage_budget(),checkpoint=checkpoint),None
-    except (hmatrix.HMatrixRejected, hmatrix.OperatorIntegrityError, MemoryError) as exc:
+    except hmatrix.OperatorIntegrityError:
+        # Do not treat corruption as a normal rank/fit rejection.
+        # The outer Automatic handler owns clean replay and cause chaining.
+        raise
+    except (hmatrix.HMatrixRejected, MemoryError) as exc:
         reason='{}: {}'.format(type(exc).__name__,exc)
         # Retry over-budget pairs independently. Mixed sheets also retry
         # a joint fit rejection since the other polarization may still
--- a/execution/options.py
+++ b/execution/options.py
@@ -824,7 +824,7 @@
             failures=[]
             modes=[value['factorization']]+(selection.get('retry_order',[]) if selection else [])
             attempts = [(mode, None, None) for mode in modes]
-            integrity_cause = None
+            retry_cause = None
             configured_threads = value['assembly_threads']
             # The forecast of this request (its candidate meshes, priced and
             # admitted) is visible to the adaptive controller, which would
@@ -850,13 +850,17 @@
                         raise
                     if (mode == 'compressed' and automatic_policy_requested()
                             and _PUBLIC_DEPTH.get() == 1 and tile_reason is None):
-                        from ghost_backend.compressed.hmatrix import SheetCorrectionRejected
+                        from ghost_backend.compressed.hmatrix import SheetCorrectionRejected, TransmissionCorrectionRejected
+                        if isinstance(exc, TransmissionCorrectionRejected) and index + 1 < len(attempts):
+                            # Keep the reason across an already priced retry.
+                            # Do not add an unchecked transmission tile path.
+                            retry_cause = TransmissionCorrectionRejected(str(exc))
                         if isinstance(exc, (SheetCorrectionRejected, OperatorIntegrityError)):
                             if isinstance(exc, OperatorIntegrityError):
                                 import warnings
                                 # Keep the original error without a traceback that
                                 # would pin the failed operator through the retry.
-                                integrity_cause = OperatorIntegrityError(str(exc))
+                                retry_cause = OperatorIntegrityError(str(exc))
                                 reason = 'OperatorIntegrityError: ' + str(exc)
                                 warnings.warn('Discarding the damaged operator and replaying the request. '
                                               + reason, RuntimeWarning, stacklevel=2)
@@ -869,8 +873,8 @@
                             # Never add an unpriced dense attempt or repeat it.
                             attempts.append(('compressed', reason, retry))
                     if index == len(attempts)-1:
-                        if integrity_cause is not None:
-                            raise exc from integrity_cause
+                        if retry_cause is not None:
+                            raise exc from retry_cause
                         raise
                     failures.append(dict(backend=mode,error=type(exc).__name__,message=str(exc),
                                          wall_seconds=time.perf_counter()-attempt_start))
```
