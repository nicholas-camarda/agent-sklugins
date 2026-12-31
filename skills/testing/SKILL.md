---
name: testing
description: Use when writing, changing, planning, running or reviewing tests, test suites or checks, including adversarial tests and tests of skills or agents. Also use when tests are slow, repeated or run one after another.
---

# Test for the most faults in the least time

A fast suite that misses a fault has failed. So has a thorough one that repeats the same costly step for every test. Aim for both: each test isolates one way to be wrong, and shared costs are paid once.

This skill grants no permission. Follow the project's required checks, review rules and data limits. Scale to the job: one small test needs only steps 1 to 3, and a suite that finishes in seconds needs no new machinery.

## Design

1. **Name the faults first.** For each test, say which wrong result it would catch. Attack the likely ones: missing, repeated, conflicting, out of order, stale, exactly at a limit, interrupted partway, two at once, wrong unit or time zone. Add a control that must stay unchanged.
2. **Find what already covers it.** Extend that test with a case instead of building a second setup. One test per fault, not per input that fails for the same reason.
3. **Use the cheapest level that can fail for that reason.** Try a plain function, then one component, then the whole path. Keep a few whole-path tests to prove the parts connect. Put the many cases lower down.
4. **Separate the fixed cost from the test.** List every costly step: compiling, starting a server or simulator, loading a large file, a database, the network, a model call, waiting. If the step is not what the test checks, do it once for each distinct input and share the result. Replace sleeps with a controlled clock or an event. Use the smallest made-up data that can show the fault.
5. **Run in parallel by default.** Give every test its own folder, port, data and account. Spread test by test when one group dominates, and start the longest first. Leave cores free for whoever uses the computer, and count workers inside workers. Run something alone only for a real reason, such as one physical device, the active window or real timing. Write that reason beside it.

## Share safely

A shared result that is wrong or old hides faults in every test that uses it.

- Name it by everything that can change it: source, options, inputs and tool version. Otherwise make it new for each run.
- Let one process make it while the others wait. Move it into place only when complete. If making it fails, fail every test that needs it and show why.
- Share only what no test changes. Copy anything a test writes to.
- If the costly step is itself under test, keep a test that performs it for real.

Read [recipes](references/recipes.md) for pytest, Swift, R, JavaScript and tests of skills or agents.

## Run

1. While editing, run the one test, then its group. Run the full check once, on the finished commit. Do not run a group separately just before a full check that includes it.
2. Reuse a pass until something it depends on changes. Combine ready changes into one full check where the project allows it.
3. Start independent checks together. Two groups that already fill the cores gain nothing from overlapping, so measure before claiming it helped.
4. Expect a duration before starting. If a run passes twice that, or a focused run passes a minute, find out what it is doing while it continues. Do not just wait, and do not restart it without a reason.

## Measure

After adding or changing a suite, and whenever one feels slow, run the time check on its results:

`python3 <testing>/scripts/test_time.py RESULTS... --workers N --wall SECONDS`

It reads JUnit XML files and XCTest logs. It names a group that sets the length of the run, a cost that every test in a group repeats, workers left idle and tests that ran more than once. Fix a finding in the tests you are changing. For anything else, report its measured cost and the fix. Where the project has a check script, propose a limit that fails when one group grows too large, so that it cannot come back unnoticed.

## Prove it is at least as good

Before calling a changed suite faster or better:

- **Same coverage.** Compare the lists of tests before and after. Each ran exactly once, with no new skip and no looser assertion.
- **Same faults caught.** Break the real code in a few places and confirm the right tests fail for the right reason. Include one fault inside whatever is now shared, to prove it is not stale. Restore the code.
- **Steady.** Run the parallel suite again in another order. A test that passes only alone or only in order shares state. Fix that instead of retrying it.
- **Faster.** Give the time before and after under similar load. Say which one was estimated.

Never gain speed by dropping cases, shrinking a check below the fault it looks for, or replacing the code under test with a stand-in. If a required check is slow and cannot be made faster safely, keep it and say so.

Report the faults covered, the time before and after, what is shared, what still runs alone and why, and what remains untested.
