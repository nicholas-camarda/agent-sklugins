# GitHub tracking for an active project

Use this procedure for an authorized setup, recording request or execution round. Complete missing steps and verify them. Keep proposals and inspections read-only. Honor local-only requests. Follow the repository's rules and the user's limits on publication. Use the installed GitHub tools or CLI against the verified host. Before the first write, confirm the repository from the request, the current checkout and its remote.

Every round uses this page. Read these only when they apply:

- **[Set up or repair tracking](tracking-setup.md)** for a setup or recording request, or when the roadmap, a phase, a board or a permission is missing, unclear or in conflict. Read it before creating a roadmap, phase or board or writing a phase description.
- **[Place work on the roadmap](issue-placement.md)** before creating, combining, moving or closing an issue as replaced, and whenever a decision, finding or change of direction is not yet recorded.
- **[Close a phase](phase-close.md)** when a phase's finish conditions look met, when it has no open issues left, or before closing any milestone.

## Keep each fact in one place

| Fact | Only home |
| --- | --- |
| Phases, their order and progress | Milestones, one per phase or release |
| Work and when it is done | Small issues, each in one milestone or labeled `unscheduled` |
| What is underway now | Project board, only where work runs in parallel. Otherwise open or closed |
| Purpose, phase links in order and owner decisions | Pinned roadmap, at most 250 words, with no task checklists or history. Steps the owner approved go under **Approved steps**, which has no word limit |
| What happened, including each merge | Comments on the work issue |

**Put work in the right phase.** Ask whether the phase could finish without the issue. If it could, move the issue later or mark it `unscheduled`. Otherwise add a line to its body naming the finish condition it serves, such as `Needed for: 2, because the totals differ today.` Record real dependencies with GitHub's “blocked by” link so that work placed before its prerequisite is detected. The approved plan settles the first placement. Ask the owner before moving work between phases when that changes what a release contains.

**Protect approved steps.** Save the full plan the owner approved, including its later stages, as a comment on the work issue before summarizing it. List its steps in order under `## Approved steps` on the roadmap and tick them there. The checked sender refuses an edit that loses, rewords or reorders one. Add `--steps-approved` only after the owner agreed to that exact change. To save space cut status text, never a step.

**Keep issues small.** A round is not a deliverable, so never collect a whole round in one issue. Put each worker’s findings on the issue for that result. When the phase check says an issue is nearly full, split it before adding anything. Give each new deliverable its own issue that one or two pull requests can finish. Link it from any larger issue instead of adding it there as another checkbox. Checkboxes are for the steps inside one deliverable, so a step that belongs to an open issue stays in that issue. Leave existing large issues alone until part of one is about to start. Then propose moving that part, word for word, into its own issue.

**Record each merge.** Do this once, right after merging, on the work issue rather than the roadmap. If a comment already records it, add nothing. Do not post round summaries on work issues.

1. Comment with the pull request number, what changed and how it was checked.
2. Tick only the steps that evidence proves. A merge does not prove an installed or real-world check.
3. Close the issue when every step is done or moved with a link. The board follows automatically where that is set up. Otherwise update it.

In a pull request write `Closes #N` only if it finishes the issue. Otherwise write `Part of #N`.

**Publish safely.** Read every complete draft for sensitive details, including titles, links and attachments. Follow the applicable publication rules for issues and pull requests. Where the checked sender is required, use `gh private-post issue create --repo OWNER/REPO --title "TITLE" --body-file FILE` and the corresponding edit or comment command. Add `--milestone "TITLE"`, `--unscheduled` or `--roadmap` when creating an issue. The sender does not cover milestones, so check their titles and descriptions for private details yourself. If a required check is unavailable, stop that write. Re-read before editing to preserve concurrent changes. Use returned URLs and IDs for subsequent steps.

Close a milestone only after its finish conditions are verified. An empty list of open issues is not enough.

Check the result with `python3 <sitrep>/scripts/phases.py --repo OWNER/REPO`. It is read-only and lists missing phases, missing conditions, likely misplaced work, recent merges missing from their work issue, work on the roadmap that has no phase, issues with no room left, closed issues whose open steps were not carried over and records that disagree. It cannot judge whether a stated reason or a ticked step is true.

## Verify and resume safely

Read the saved roadmap and work issues back. Verify pin, content, links, owner, Project visibility, repository association and membership by issue URL or node ID. Compare status with the issue and check for duplicates. A successful command alone is insufficient.

If interrupted or a write times out, query the affected object before retrying. Preserve confirmed changes. Reuse completed steps and report the exact unverified part. An unchanged repeat should perform zero writes, including duplicate comments. Return the verified links, what was created or reused and any blocker. For tracking-only or record-only requests stop here. Start no dependent work while a required recording step remains unverified.
