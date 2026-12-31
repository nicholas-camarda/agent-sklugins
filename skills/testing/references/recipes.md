# Recipes

Check the installed version's documentation before relying on an option.

## pytest

- `pytest -n N` needs `pytest-xdist`. `-n auto` takes every core, so give a number when anything else is running. `--dist loadfile` keeps a file on one worker, `--dist worksteal` rebalances uneven tests.
- With xdist, a session fixture runs **once in each worker**, not once in all. To build something once in all, use a folder under `tmp_path_factory.getbasetemp().parent` named by the `testrun_uid` fixture, which is new for each run and the same in every worker. Name the result by a hash of its inputs. Hold a file lock, build into a temporary name, then rename it when complete. Without the run's name, a fixed `--basetemp` can hand back an old result.
- `--durations=20` lists the slowest tests, setup included. `--junitxml=FILE` feeds the time check.

## Swift

- `swift test --parallel --xunit-output FILE` runs tests in several processes. Window focus and animation timing need one process of their own.
- Never call the compiler inside each test. Compile each distinct program once in a run, name it by its options and source, and pass the case as an argument.
- Build once, then run several test processes against that build. Two builds in one folder block each other.

## R

- `Config/testthat/parallel: true` in `DESCRIPTION` with edition 3 runs files in parallel. `Config/testthat/start-first` puts the slow ones first. Work is split by file, so split a file that dominates.
- Setup and helper files run again **in each worker**, so a model fitted there is fitted several times. If one test file uses it, fit it at the top of that file. If several do, fit it before the workers start, save it in a folder new for that run, and only read it in the tests. Keep one small test that does the real fit. Set the seed inside each test, because order can change.
- `JunitReporter` feeds the time check. It runs the files one at a time and writes one row for each assertion, so the slowest result it shows is one row, not a whole test. It also changes spaces and punctuation in names, so `fit one` and `fit-one` look the same. Add up rows with one name only when the names stay different within the file. Otherwise rename the tests first. Use it for the cost of each test, not for the length of the parallel run. The times that a parallel run returns for each test are not reliable.

## JavaScript

- Vitest and Jest run files in parallel already. Split a file that dominates. Start a server or browser once per run, with separate data for each test.

## Skills, prompts and agents

The costly step is the model call, so each conversation must earn its place.

- Test scripts, wording rules and file changes with ordinary code. Use live conversations only for behavior, and only where the user has allowed separate agents or sessions.
- Write each case as real wording in a made-up project. Pair it with a control where the right answer is to do nothing or something else. Run the same cases without the skill to see whether it helps.
- Give each conversation its own folder and run them together, within the usage limit. Try two first, because a broken harness wastes the whole batch.
- Score what changed on disk and what was sent, not the wording. Read every failure and some passes. A loose score can pass a bad answer.
- After a fix, rerun the affected cases and their controls. Run the full set once at the end, unless every case already passed on the final version.
