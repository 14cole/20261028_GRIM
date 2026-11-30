"""Find an exported Claude 0914b0a audit tree and a GHOST 0ebf027 checkout."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.getenv("CLAUDE_ROOT", HERE.parent / "claude")).resolve()
AUDITS = ROOT / "audits" / "claude-2026-11-30"
SURVEY = AUDITS / "methods-survey"
RECORDS = SURVEY / "results"
OUT = Path(os.environ.get("REVIEW_OUT", HERE / "results")).resolve()
OUT.mkdir(exist_ok=True, parents=True)
os.environ.setdefault("GRIM_ROOT", str(HERE.parent / "baseline"))
sys.path[:0] = [str(SURVEY), str(AUDITS / "precision-review")]
