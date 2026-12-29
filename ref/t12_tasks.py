"""Blind workflow expectations, no solver imports."""
from pathlib import Path
import json
jobs=[
'Build 0.100 in PEC absorber 8–12 GHz. Test plausible magnetic constant ε 6−1.5j μ 1.8−0.8j; read back thickness, endpoints, performance.',
'Check same nominal absorber with shared ±5% thickness tolerance. Verify 0.095, 0.100 and 0.105 in are inside worst curve.',
'Mix two ingredients, including magnetic filler. Try equal shares by volume. Verify magnetic property output is nonunity and passive.',
'Export nominal coating CSV and check GHOST handoff instructions. Check frequency units Hz, impedance in ohms and outer-face convention. Do not launch GRIM.']
Path('cases/t12.json').write_text(json.dumps(jobs,indent=2)+'\n')
