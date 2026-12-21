from pathlib import Path
import hashlib
pins={"base":"71a0351bce4e488db623788a1c6b53f5bd65284bcc527960549f5d13813c8db6","tools/GHOST":"fc5ce819578e7fead66c1dd01bc77a3b3e6aace2120b3cf2fb8f0174f8b9ce35","p79/tools/GHOST":"ea85de5f80dc06435e64b71ee47dc86893a733d96d2b94da9c23e4167d611cd0","combo/tools/GHOST":"9a45c9a75f7df3e52a24fc8a88bea09e35c602cde75132b55c22d0ec24065048"}
def verify(root):
    a=hashlib.sha256((Path(root)/'ghost_backend/execution/frequency_sweep.py').read_bytes()).hexdigest()
    if a!=pins[root]: raise RuntimeError(f'Unexpected scheduler revision {root}: {a}')
