"""Disable just the packed diagonal factor, retaining identical assembly and joins."""
from unittest.mock import patch
from .measure import main

if __name__=='__main__':
    with patch('fullwave.reciprocal.MIN_SIZE',2**31):
        main()
