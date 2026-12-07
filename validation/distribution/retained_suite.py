"""Run baseline tests against the installed distribution; retire two platform-only tests."""
import sys
import unittest

names = {
    "test_frequency_pool_width.TestFrequencyPoolWidth.test_accelerate_grant",
    "test_frequency_pool_width.TestFrequencyPoolWidth.test_spawned_accelerate_environment",
}
def tests(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from tests(test)
        else:
            yield test

if __name__ == "__main__":
    discovered = list(tests(unittest.defaultTestLoader.discover(sys.argv[1])))
    retired = {test.id() for test in discovered if test.id() in names}
    assert retired == names, (retired, names)
    selected = [test for test in discovered if test.id() not in retired]
    assert len(selected) == 132, (len(selected), [test.id() for test in selected if "FailedTest" in test.id()])
    print("Comparing retained platform behavior. Omitted", sorted(retired), flush=True)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(selected)).wasSuccessful())
