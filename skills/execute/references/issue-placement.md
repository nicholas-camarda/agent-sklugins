# Place work on the roadmap

Use this whenever something may need tracking: a request, decision, finding, review result, idea or change of direction, from the owner, the advisor, a worker or your own analysis. Use it before proposing a plan or starting a round too. Reading and proposing change nothing. Write only when the owner has authorized it, and as [GitHub tracking](github-tracking.md) describes.

## 1. List what needs a home

Go back to the last time the record was updated. List each decision, promise, finding, unfinished item and idea since then, including what exists only in this chat or a worker's report. Account for every one at the end. The next chat cannot see this one.

## 2. Read the plan before the item

Read the roadmap, each phase's outcome and finish conditions, and the titles of all open issues. Run the [phase check](../../sitrep/scripts/phases.py) with `--repo OWNER/REPO`. Once a round is enough, then read only what changed.

For each item search open **and closed** issues by goal, cause, affected part and earlier names. Titles alone mislead. Open the body and latest comments of each near match, and follow notes that say where work went. If nothing matches, say what you searched. An unread page or a failed search is not proof that no issue exists.

## 3. Give each item one answer

| Answer | When | What to do |
| --- | --- | --- |
| Covered | An open issue already promises this result | Change nothing, or add the missing detail there |
| Extend | It is a step toward an open issue's result, proved by the same check | Add the step to that issue |
| Combine | One change and one check would finish two open issues | Keep the one being worked on or holding the decisions. Move the rest in |
| Link | One cause, but results proved separately | One issue for the cause. The others are blocked by it |
| Replaced | An approved redesign removes the code | Carry its failing cases and any risk of wrong results, lost data or exposure into the redesign. Drop only what the owner agreed to drop |
| Reopen | A closed issue's own finish condition turns out to be unmet | Reopen it with the evidence |
| New | None of these fit and the work is approved | Create one issue for one result, in a phase |
| No issue | It fits in the current pull request, was already declined, or is an idea nobody approved | Say which. Offer an unapproved idea to the owner. Leave parked work parked unless new evidence changes the reason |

Similar words are not the same work, and different words can be. Ask two questions. Would one finished change let both close? Would closing one hide something the other still needs? For example, “the phone total is wrong” and “the desktop total is wrong” are one issue if a shared rule is wrong, and two if each screen has its own fault.

Never combine only to shorten the list. Never stretch an issue beyond what one or two pull requests can finish.

## 4. Test it against the whole plan

Step back before writing. An item can fit its issue and still be wrong for the project.

- **Purpose.** Which finish condition fails without it? If none, it belongs later or unscheduled. Check the reverse too: a finish condition with no issue is missing work.
- **Conflict.** Does it contradict a recorded decision, hold or design? Settle which one stands and correct the other in the same pass, so that two records never disagree.
- **Knock-on.** Does it make other open work unnecessary, or change what comes first? After a change of direction, recheck every open issue in the phases it touches, not only the new one.
- **Shared cause.** Do several issues patch the same fault in different places? Plan one repair, as [Mobilize](../../mobilize/SKILL.md) describes.
- **Cost.** What does it delay? Name it. Say so if the work is growing past its goal, even when the owner suggested it.

**One sequence.** Milestones are the only long-term order. A round is a batch of work inside them, so name the phases it serves. Never plan future rounds as a second numbered list beside the phases. The one exception is the list of steps the owner approved, which [GitHub tracking](github-tracking.md) protects. If a stage has no phase, propose one. Work that is underway belongs in a phase, never `unscheduled`.

## 5. Decide or ask

Within authorized work, do these and report them: extend, link, reopen, create issues for approved work, correct a phase when no release changes, and combine when nothing is dropped.

Ask the owner once, with one short list and a reason in a few words for each, before dropping work, parking it, changing what a release contains, adding a phase or changing direction. A review of the whole backlog always gets that list first. Do one when direction changes, a phase closes or the owner asks, unless the project sets its own times.

## 6. Move without losing anything

Write the destination first and close the source last.

1. Save the source issue's text to a local file outside Git.
2. Check that the destination has room. The phase check names issues that are nearly full. Use another issue for the new steps instead of trimming a full one.
3. Put a line `From #SOURCE:` in the destination's body. Under it copy each unfinished item word for word, plus any decisions and holds. Move the “blocked by” links. If the owner approved shorter wording, name the items it replaces in the closing comment.
4. Run `python3 <execute>/scripts/moved.py --repo OWNER/REPO --roadmap SOURCE --before SAVED_FILE`. It calls the source the roadmap, so “Still in the roadmap” is expected. Nothing may be missing, except items the owner agreed to drop or shorten.
5. Close the source as not planned, with a comment that begins `Combined with #N`, `Replaced by #N` or `Dropped:` and gives the reason. Each issue named there must hold its share. A list kept in a third issue is not a transfer, because it goes when that issue closes.
6. Update the roadmap only if the priority, order or a decision changed. Run the phase check again.

If interrupted, read both issues before continuing.

## 7. Show the result

| Item | Home | Why there | Change |
| --- | --- | --- | --- |

Say what was combined, created, moved or left alone, and mark each change as proposed or done. Then list what exists **only in this conversation**, or say that nothing does. If anything is waiting to be recorded, give the exact `$execute` or `/execute` line that would record it.
