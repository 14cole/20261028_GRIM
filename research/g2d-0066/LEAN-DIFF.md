# QR lifetime variant against G2D-0063

Research diff only. Use [lean.py](lean.py) on a disposable copy.

```diff
--- a/ghost_backend/linalg/sweep.py
+++ b/ghost_backend/linalg/sweep.py
@@ -205 +205,2 @@
-            difference = value - candidate @ recovery
+            difference = candidate @ recovery
+            np.subtract(value, difference, out=difference)
@@ -316,6 +317,11 @@
-    recovery = state.q.conj().T @ scaled
-    remainder = scaled - state.q @ recovery
-
-    correction = state.q.conj().T @ remainder
-    recovery += correction
-    remainder -= state.q @ correction
+    # The normalized batch is private and no longer needed after projection.
+    remainder, scaled = scaled, None
+    if existing:
+        recovery = state.q.conj().T @ remainder
+        remainder -= state.q @ recovery
+        correction = state.q.conj().T @ remainder
+        recovery += correction
+        remainder -= state.q @ correction
+    else:
+        recovery = np.empty((0, count), dtype=complex)
+        correction = None
@@ -344 +350 @@
-                remainder = scaled.copy()
+                remainder, scaled = scaled, None
@@ -376 +382,6 @@
-    result = state.x @ recovery + new_solution @ extension
+    if not existing:
+        result = new_solution @ extension
+    else:
+        result = state.x @ recovery
+        if rank:
+            result += new_solution @ extension
```
