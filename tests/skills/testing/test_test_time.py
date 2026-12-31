"""Synthetic tests for skills/testing/scripts/test_time.py. Each finding has a case that shows it and a control that must stay quiet."""

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("test_time", ROOT / "skills/testing/scripts/test_time.py")
test_time = importlib.util.module_from_spec(spec)
sys.modules["test_time"] = test_time
spec.loader.exec_module(test_time)


def junit(groups):
    cases = "".join(f'<testcase classname="{group}" name="t{n}" time="{seconds}"/>'
                    for group, times in groups.items() for n, seconds in enumerate(times))
    return f'<?xml version="1.0"?><testsuites><testsuite>{cases}</testsuite></testsuites>'


class TestTimeTests(unittest.TestCase):
    def run_on(self, *texts, options=()):
        with tempfile.TemporaryDirectory() as folder:
            files = []
            for n, text in enumerate(texts):
                files.append(Path(folder) / f"{n}.log")
                files[-1].write_text(text)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = test_time.main([*map(str, files), *options])
        return code, out.getvalue() + err.getvalue()

    def test_a_step_every_test_repeats_is_named_with_what_it_costs_in_all(self):
        code, out = self.run_on(junit({"Slow": [14.0] * 9 + [40.0], "Quick": [0.1] * 50}))
        self.assertEqual(code, 1)
        self.assertIn("REPEATED COST    Slow", out)
        self.assertIn("at least 14.0 s, about 140 s in all", out)
        self.assertNotIn("Quick:", out)

    def test_one_slow_test_among_quick_ones_is_no_repeated_cost(self):
        self.assertEqual(self.run_on(junit({"Mixed": [0.1] * 9 + [60.0]}))[0], 0)

    def test_a_few_tests_already_quick_need_no_change(self):
        self.assertEqual(self.run_on(junit({"Small": [2.0] * 6}), options=["--workers", "4"])[0], 0)

    def test_a_group_that_sets_the_length_is_named_unless_the_run_was_shorter_than_it(self):
        text = junit({"Long": [0.5] * 400, "Rest": [0.5] * 100})
        code, out = self.run_on(text, options=["--workers", "4", "--wall", "205"])
        self.assertEqual(code, 1)
        self.assertIn("SETS THE LENGTH  Long: 200 s. An even split over 4 workers is 62 s.", out)
        self.assertNotIn("Rest:", out)
        self.assertEqual(self.run_on(text, options=["--workers", "4", "--wall", "70"])[0], 0)
        self.assertNotIn("SETS THE LENGTH", self.run_on(text)[1])

    def test_idle_workers_are_named_and_busy_ones_are_not(self):
        text = junit({f"G{n}": [0.5] * 40 for n in range(10)})
        self.assertIn("IDLE WORKERS     On average 1.0 tests ran at once with 8 workers.",
                      self.run_on(text, options=["--workers", "8", "--wall", "200"])[1])
        self.assertEqual(self.run_on(text, options=["--workers", "8", "--wall", "30"])[0], 0)

    def test_a_group_run_twice_is_named_with_the_time_it_cost(self):
        text = junit({"Again": [0.5] * 80})
        code, out = self.run_on(text, text)
        self.assertEqual(code, 1)
        self.assertIn("80 tests ran more than once, 40 s in all", out)

    def test_xctest_logs_are_read_and_an_unfinished_test_is_left_out(self):
        log = "".join(f"Test Case '-[Kit.Delivery test{n}]' started.\nTest Case '-[Kit.Delivery test{n}]' passed (15.000 seconds).\n"
                      for n in range(6)) + "Test Case '-[Kit.Delivery testLast]' started.\n"
        code, out = self.run_on(log)
        self.assertEqual(code, 1)
        self.assertIn("6 tests, 90 s", out)
        self.assertIn("REPEATED COST    Delivery", out)

    def test_unreadable_or_empty_results_are_never_reported_as_fine(self):
        for text in ("", "no tests here", "<testsuites></testsuites>", "<testsuites><broken"):
            with self.subTest(text=text):
                self.assertEqual(self.run_on(text)[0], 2)
        self.assertEqual(self.run_on(junit({"Fine": [0.1]}), "")[0], 2)

    def test_a_time_with_a_thousands_separator_is_read(self):
        text = '<testsuite><testcase classname="A" name="t" time="1,234.5"/></testsuite>'
        self.assertIn("1234 s of test time", self.run_on(text)[1])


if __name__ == "__main__":
    unittest.main()
