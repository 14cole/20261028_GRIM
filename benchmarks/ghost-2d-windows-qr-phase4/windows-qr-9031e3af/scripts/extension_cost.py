"""Supplemental cost study chosen after the higher-order and sheet accuracy tests."""

from timing import schedule


def create():
    high = [(k, c, 4) for k in ("largeP2", "largeP3") for c in ("cost", "fitQR", "wQR")]
    # On the original P2 mesh only tight changed overall qualification with support.
    high.append(("largeP2", "tQR", 4))
    schedule("37-ordercost", high)
    transfer = [(k, c, 4) for k in ("bridge60t4", "sheet40t4") for c in ("fitQR", "wQR")]
    # This larger full-support control takes the ordinary route at either fit.
    transfer.append(("bodiesLarget4", "fitQR", 4))
    schedule("38-transfercost", transfer)
    schedule("40-finecost", [(f"again56t{t}", c, 4) for t in (1, 4) for c in ("wQR", "cost")])


if __name__ == "__main__":
    create()
