"""Compare sampled and sketched incident field selection through the full API."""
from functools import partial
from .measure import main
from fullwave import direct


if __name__=='__main__':
    direct.rhs_subset = partial(direct.rhs_subset,sketch=False)
    main()
