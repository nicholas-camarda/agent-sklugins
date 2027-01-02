# Clean up an overgrown roadmap

Turn a long roadmap into one short page without losing anything. This changes the project record only. Start no code, merges or workers. A roadmap cleanup is unrelated to the `cleanup` skill, which removes local branches and folders.

## 1. Preview and wait

This step is read-only. A plain request to clean up a roadmap authorizes only this step. Skip it only when the user has already approved a plan that says where things go. “Just do it” without such a plan still gets the preview.

Read the whole roadmap and its comments, every issue it names, the milestones and the open pull requests. Run the [phase check](../../sitrep/scripts/phases.py). Then show, briefly:

1. **Phases in order**, with what each delivers and its numbered finish conditions. Keep existing ones. Mark each new one as a proposal.
2. **Which issues move between phases and why.** Say plainly when a move changes what a release contains.
3. **Where every open item goes**, grouped by destination with counts that add up to the total. Send each item to the issue it names. If it names several or none, choose the closest and flag it. List items with no clear home as questions.
4. **Where other text goes.** Holds, standing instructions, baselines and decisions outside checkboxes are easy to lose. Account for each paragraph.
5. **The new roadmap**, at most 250 words, in the form set by [GitHub tracking](github-tracking.md).
6. **Limits.** An issue body or comment holds 65,536 characters. Propose a new issue for any destination that would pass about 60,000.

If work is active, say who else is writing to these issues. Prefer a pause, or a point after the current delivery. End with one question asking for approval of the moves, the new phases and issues, and the new roadmap. For a public repository, also show the exact text to be published.

## 2. Move, then check, then shorten

After approval follow [GitHub tracking](github-tracking.md) for every write. Use one writer. Keep this order, so that an interruption never leaves an item without a home.

1. **Save the original.** Re-read the roadmap. Save its exact text to a local file outside Git, then post it in full as a comment, split if needed. Read it back and compare. If the privacy check refuses the text, keep the local copy, report it and do not bypass the check.
2. **Prepare the destinations.** Create or update the approved milestones and issues. Reuse matching ones.
3. **Copy the items** word for word as unchecked boxes. Re-read each issue just before writing and keep edits made by others. Do not merge, shorten or tick items. Report likely duplicates instead.
4. **Check before shortening.** Run `python3 <execute>/scripts/moved.py --repo OWNER/REPO --roadmap NUMBER --before SAVED_FILE`, adding `--also FILE` for a saved comment that holds items. At this point “Still in the roadmap” is expected. Nothing may be missing.
5. **Shorten the roadmap.** Re-read it first. If it changed since step 1, move the new items and repeat the check. Then replace it with the approved text, linking the saved original.
6. **Verify.** Run the item check again. It should list no problems. Run the phase check and fix what this cleanup covers. Confirm that every hold still exists in its new place, by name, and every approved step is still on the roadmap.

If interrupted, run the item check first. It shows what still needs moving.

Report the old and new length, the number of items moved, anything changed or unresolved, and the links. Then give the user the new phase view.
