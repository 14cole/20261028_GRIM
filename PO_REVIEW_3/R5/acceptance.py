"""Run the unmodified R2 acceptance checks inside the trial context."""
import sys
from trial import trial
import run

if __name__ == "__main__":
    with trial():
        sys.exit(run.main())
