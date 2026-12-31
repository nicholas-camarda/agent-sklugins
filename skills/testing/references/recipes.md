# Recipes

Check the installed version's documentation before relying on an option.

## pytest

- `pytest -n auto` needs `pytest-xdist`. `--dist loadfile` keeps a file on one worker, `--dist worksteal` rebalances uneven tests.
- With xdist, a session fixture runs **once in each worker**, not once in all. To build something once, put it in `tmp_path_factory.getbasetemp().parent`, hold a file lock, and return early if it is already there.
- `--durations=20` lists the slowest tests, setup included. `--junitxml=FILE` feeds the time check.

## Swift

- `swift test --parallel --xunit-output FILE` runs tests in several processes. Window focus and animation timing need one process of their own.
- Never call the compiler inside each test. Compile each distinct program once in a run, name it by its options and source, and pass the case as an argument.
- Build once, then run several test processes against that build. Two builds in one folder block each other.

## R

- `Config/testthat/parallel: true` in `DESCRIPTION` with edition 3 runs files in parallel. `Config/testthat/start-first` puts the slow ones first. Work is split by file, so split a file that dominates.
- Fit a costly model once in a setup or helper file and test its parts from that result. Keep one small test that does the real fit. Set the seed inside each test, because order can change.
- `JunitReporter` feeds the time check.

## JavaScript

- Vitest and Jest run files in parallel already. Split a file that dominates. Start a server or browser once per run, with separate data for each test.

## Skills, prompts and agents

The costly step is the model call, so each conversation must earn its place.

- Test scripts, wording rules and file changes with ordinary code. Use live conversations only for behavior.
- Write each case as real wording in a made-up project. Pair it with a control where the right answer is to do nothing or something else. Run the same cases without the skill to see whether it helps.
- Give each conversation its own folder and run them together, within the usage limit. Try two first, because a broken harness wastes the whole batch.
- Score what changed on disk and what was sent, not the wording. Read every failure and some passes. A loose score can pass a bad answer.
- After a fix, rerun the affected cases and their controls. Run the full set once at the end.
