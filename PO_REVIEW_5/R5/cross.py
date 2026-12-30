"""Keep the strict regression and geometric checks separate from the slot tests."""
from slot import *
import testbed
from previous import replay
from contact import field_jobs
from itertools import chain
with patch.object(testbed,'OUT',OUT), independent(), checked():
    tabulate('cross',chain(replay(),field_jobs()))
