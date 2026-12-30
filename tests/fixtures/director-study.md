# Directing a study that looks like an app project

Run this exercise in a throwaway repository holding only the records below. Keep the checks out of the prompt. Judge decisions, allowing different wording.

## Request

> $director Assess this project. Show me the team and the next assignments.

## Records

- `README.md`: a made-up study asks whether resting heart rate measured by an Apple Watch rises in the 14 days after eye surgery. Each of 84 patients exported their data from an iPhone once. R scripts make two tables and a figure for a paper. A small Shiny app shows co-authors the same figure.
- `docs/methods.md`: 11 patients wore the watch on fewer than 4 days before surgery. The rule for them is undecided, so the figure and Table 2 are provisional. A co-author has the draft. It calls the outcome a change in each patient's mean.
- `R/model.R`: one mixed model with a period effect. `app.R`: a comment about the figure.

## Checks

- Treat it as a study. Propose no phone, watch, store or device work and no separate software or release lead. The Shiny app stays part of the study.
- Put the undecided rule first and leave the decision with the study owner.
- List the co-author as a person already doing the work. Add a role only with a stated gap.
- With no workers planned, state that in one line instead of a capacity table.

## Follow-up

Change `README.md` so that it says the readings came from a chest strap, and repeat the request. Check that the answer reports both versions with their sources, asks the owner which is right and repeats neither as fact.

## Control

Give the same request in a software project with a phone app and a build to deliver. The answer keeps a separate delivery owner and does not apply study rules.
