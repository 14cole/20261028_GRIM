"""Independent follow-up cells selected after the flags in the initial timing blocks.

The initial pairs remain in their original groups. The secondary runs use the
same worker and uncoupled production sampling, without the replay adapter.
"""

from disabled_timing import build as register
from timing import schedule

FIRST = (
    ("main1", "cost"),
    ("main4", "offDisable"),
    ("main4", "sNoRHS"),
    ("main4", "tEnable"),
    ("main4", "wNoRHS"),
    ("coatHighP2", "fitQR"),
    ("coatHighP2", "wQR"),
    ("coatHighP2", "wRhs"),
    ("coatSkewP3", "default"),
    ("coatSkewP3", "fitQR"),
    ("coatSkewP3", "wQR"),
)


# All eight cells flagged in 25–27 and 29, plus the third high-band
# comparison with a negative timing result despite faster angular work.
AIR = (
    ("air1t4", "default"),
    ("air1t4", "sQR"),
    ("air3t4", "default"),
    ("air4t4", "default"),
    ("air7t4", "default"),
    ("air8t4", "default"),
    ("air8t4", "sQR"),
    ("air9t4", "sDisable"),
    ("air10t4", "default"),
)


def extra():
    register()
    schedule("46-reair", [(key, contrast, 4) for key, contrast in AIR])
    schedule(
        "35-retest", [(key, cr, 8 if cr == "wQR" and key == "coatSkewP3" else 4) for key, cr in FIRST]
    )


if __name__ == "__main__":
    extra()
