"""Run the ordinary API with a controlled split threshold for a field test."""
import sys
from unittest.mock import patch
from fullwave.hierarchy import plan
from .measure import main


if __name__=='__main__':
    threshold = int(sys.argv.pop(1))
    if threshold<0:
        raise ValueError('Use zero for no split or a positive column threshold')

    def override(*args,**kwargs):
        return dict(plan(*args,**kwargs),split_minimum=threshold)

    with patch('fullwave.hierarchy.plan',override):
        main()
