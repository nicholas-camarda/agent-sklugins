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
        self.assertIn("MAY REPEAT A COST   Slow", out)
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
        self.assertIn("MAY SET THE LENGTH  Long: 200 s. An even split over 4 workers is 62 s.", out)
        self.assertNotIn("Rest:", out)
        self.assertEqual(self.run_on(text, options=["--workers", "4", "--wall", "70"])[0], 0)
        self.assertNotIn("MAY SET THE LENGTH", self.run_on(text)[1])

    def test_idle_workers_are_named_and_busy_ones_are_not(self):
        text = junit({f"G{n}": [0.5] * 40 for n in range(10)})
        self.assertIn("IDLE WORKERS        On average 1.0 tests ran at once with 8 workers.",
                      self.run_on(text, options=["--workers", "8", "--wall", "200"])[1])
        self.assertEqual(self.run_on(text, options=["--workers", "8", "--wall", "30"])[0], 0)

    def test_a_group_run_twice_is_named_with_the_time_it_cost(self):
        text = junit({"Again": [0.5] * 80})
        code, out = self.run_on(text, text)
        self.assertEqual(code, 1)
        self.assertIn("80 tests have more than one result, at least 40 s extra", out)

    def test_xctest_logs_are_read_and_an_unfinished_test_is_left_out(self):
        log = "".join(f"Test Case '-[Kit.Delivery test{n}]' started.\nTest Case '-[Kit.Delivery test{n}]' passed (15.000 seconds).\n"
                      for n in range(6)) + "Test Case '-[Kit.Delivery testLast]' started.\n"
        code, out = self.run_on(log)
        self.assertEqual(code, 1)
        self.assertIn("6 results, 90 s", out)
        self.assertIn("MAY REPEAT A COST   Kit.Delivery", out)

    def test_unreadable_or_empty_results_are_never_reported_as_fine(self):
        for text in ("", "no tests here", "<testsuites></testsuites>", "<testsuites><broken"):
            with self.subTest(text=text):
                self.assertEqual(self.run_on(text)[0], 2)
        self.assertEqual(self.run_on(junit({"Fine": [0.1]}), "")[0], 2)

    def test_a_time_with_a_thousands_separator_is_read(self):
        text = '<testsuite><testcase classname="A" name="t" time="1,234.5"/></testsuite>'
        self.assertIn("1234 s of test time", self.run_on(text)[1])

    def test_a_missing_or_impossible_time_is_never_reported_as_fine(self):
        for time in ("", 'time=""', 'time="NaN"', 'time="-40"', 'time="1e309"', 'time="1,5"', 'time="soon"'):
            with self.subTest(time=time):
                text = f'<testsuite><testcase classname="A" name="ok" time="1"/><testcase classname="A" name="t" {time}/></testsuite>'
                self.assertEqual(self.run_on(text)[0], 2)
        skipped = '<testsuite><testcase classname="A" name="ok" time="1"/><testcase classname="A" name="t"><skipped/></testcase></testsuite>'
        self.assertEqual(self.run_on(skipped)[0], 0)

    def test_another_kind_of_xml_is_refused(self):
        self.assertEqual(self.run_on('<notes><testcase classname="A" name="t" time="1"/></notes>')[0], 2)
        self.assertEqual(self.run_on('<testsuites><testcase classname="A" name="t" time="1"/></testsuites>')[0], 2)

    def test_two_xctest_classes_with_one_name_stay_apart_and_nested_ones_are_read(self):
        line = "Test Case '-[{} testIt]' passed (40.000 seconds).\n"
        self.assertEqual(self.run_on(line.format("A.Same"), line.format("B.Same"))[0], 0)
        self.assertIn("RECORDED AGAIN", self.run_on(line.format("A.Same"), line.format("A.Same"))[1])
        self.assertIn("A.Outer.Inner testIt, 40.0 s", self.run_on(line.format("A.Outer.Inner"))[1])
        self.assertIn("Kit.Same testIt, 2.0 s", self.run_on("Test Case 'Kit.Same.testIt' passed (2.0 seconds)")[1])

    def test_an_xctest_result_with_no_readable_time_is_not_left_out_quietly(self):
        good = "Test Case '-[A.B testOne]' passed (1.000 seconds).\n"
        self.assertEqual(self.run_on(good)[0], 0)
        self.assertEqual(self.run_on(good + "Test Case '-[A.B testTwo]' passed (?? seconds).\n")[0], 2)

    def test_a_second_result_counts_the_same_in_either_order_and_a_skip_is_not_a_run(self):
        short, long = junit({"A": [1]}), junit({"A": [60]})
        self.assertEqual(self.run_on(short, long), self.run_on(long, short))
        skip = '<testsuite><testcase classname="A" name="t0" time="40"><skipped/></testcase></testsuite>'
        self.assertEqual(self.run_on(skip, junit({"A": [45]}))[0], 0)

    def test_tests_with_no_name_or_from_different_suites_are_not_called_the_same(self):
        self.assertEqual(self.run_on('<testsuite><testcase classname="A" time="40"/><testcase classname="A" time="40"/></testsuite>')[0], 0)
        suite = '<testsuite name="{}"><testcase classname="A" name="t" time="40"/></testsuite>'
        self.assertEqual(self.run_on("<testsuites>" + suite.format("one") + suite.format("two") + "</testsuites>")[0], 0)

    def test_impossible_settings_are_refused(self):
        for options in (["--workers", "0"], ["--workers", "9" * 311], ["--wall", "0"], ["--wall", "nan"], ["--wall", "inf"]):
            with self.subTest(options=options), self.assertRaises(SystemExit) as stopped:
                self.run_on(junit({"A": [1]}), options=options)
            self.assertEqual(stopped.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
