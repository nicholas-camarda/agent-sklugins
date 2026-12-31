---
name: sitrep
description: Use when the user asks for a project status briefing, a sitrep, or what changed since a checkpoint across related work. Report the current state without starting work.
---

# Sitrep

Answer **“Where do we stand?”** For a bare `$sitrep` or `/sitrep`, or a question about the whole project, start with what is waiting on the user, then the plan. For a narrow question such as “is the build done?”, answer it briefly and skip both, but mention a waiting question that affects the answer.

Read-only scripts do the counting. Run each as its own command, because chaining it with others can get the whole line refused. Use this skill's installed path. If one cannot run, say what is unknown. Do not rebuild its counts by hand.

## Waiting on you

Put this first, under that heading. Look in all of these places:

- Open issues labeled `needs-decision` and unticked boxes under **Decisions needed**.
- Open pull requests whose “Needs you” section asks for something, and recent comments that recommend or request a decision.
- Chats in the project's workspaces. Run `python3 <sitrep>/scripts/waiting.py --project FOLDER`. It stays on this computer. Its results are leads.

Check whether each question was already answered or no longer matters. For the rest give the question in plain words, what it holds up, where to answer and, last, your recommendation. Put the one that holds up the most first. Keep chat text private. If nothing is waiting, say so in one line. If a place could not be checked, name it.

## Show the whole plan

For a GitHub project, run `python3 <sitrep>/scripts/phases.py --repo OWNER/REPO`. It lists every phase in order from the live milestones, with closed issues, finished steps, blocked work and tracking problems.

- Give the goal and the current phase, then the phase list. Keep finished phases to one line each. For the current and next phases say what must be true to finish and what is still missing.
- A closed issue is not proof. Check the finish conditions of the current phase and any phase you call done against evidence. Keep merged, tested and in use separate.
- Report counts. Never turn them into an overall percentage or a date. Steps are checkboxes inside issues. They are a rough guide that helps when large issues stay open while work lands. If one issue holds most of the open steps, name it.
- Summarize the listed problems in plain words and say how they limit the picture, for example “5 issues have no phase, so these counts are incomplete”. Offer the fix. Do not make it.
- If no phases are recorded, say so and use the roadmap's own headings. Never invent phases. If the script reports that the tracker was not read, say progress is unknown. If it lists something as not checked, say the picture is partial.

For another tracker, give the same view from its own phases.

## Name rules that have ended

Run `python3 <project-rules>/scripts/rule_ends.py --project FOLDER --repo OWNER/REPO`, from the `project-rules` skill beside this one. Leave out `--repo` when the project is not on GitHub. Give each ended line in plain words and offer to remove it. Do not remove it here, or rely on a permission that has ended. Say nothing when none has ended.

## Check the current state

Then report what the user can actually use or rely on today.

1. Identify the project, scope and most recent correction to the request. Follow local instructions. For Git work, check status first. Inspect the existing tracker, recent decisions and the evidence closest to the outcome. This could be a release, reviewed draft, issue, run or delivered file.
2. For a comparison, name the verified starting point and explain what changed. If there is no reliable baseline, say how far the comparison goes. Check the actual version behind each important claim.
3. Distinguish proposed, underway, tested, delivered and verified in use when the difference matters. Verify active jobs from their live state where available. A request to launch work alone proves nothing about whether it started. For software, run the branch check in [merge and delivery](../release/references/software.md), without fetching, and say when what people run is not on the main branch.
4. Identify blockers, who owns them, and what would resolve them. Mention shared dependencies and work already being handled elsewhere. Separate missing evidence from evidence of failure.

Link the material claims. End with the most useful next step. Keep private evidence in its approved location.

This briefing is read-only. Do not change the tracker, start a new analysis, contact others or dispatch workers for it. If the same message also asks you to fix or start something, that does not authorize it here. Finish the briefing, change nothing, and give the exact `$execute` or `/execute` line to send, with its scope. A status question during authorized work neither cancels that work nor expands its scope.
