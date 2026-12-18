"""Increase polynomial order on the exact 5,832-unknown P1 coating snapshot."""

from campaign import cells
from design import STOCK, audit, save, task


def make():
    # Independent dense channels with the original disk spool for large matrices.
    # Keep the complete batch requests, check the actual batch admission downstream.
    save(
        "30-ordermain",
        cells(
            audit(task(f"largeP{p}", degree=p, storage="split"), [*STOCK, "s-qr", "t-qr", "w-qr"])
            for p in (2, 3)
        ),
    )


if __name__ == "__main__":
    make()
