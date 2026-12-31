# GitHub tracking for an active project

Use this procedure for an authorized setup, recording request or execution round. Complete missing steps and verify them. Keep proposals and inspections read-only. Honor local-only requests. Follow the repository's rules and the user's limits on publication. Use the installed GitHub tools or CLI against the verified host. The examples assume the CLI, a verified OWNER/REPO and current GitHub Projects.

## Discover before writing

1. Confirm the intended project and repository from the request, current checkout and remote. Check visibility, archived state, ownership, permissions and whether Issues and Projects are enabled. A fork can point to the wrong owner. If there is no GitHub repository, respect the established tracker or explain what is missing. Do not create a repository, change its visibility or switch accounts.
2. Read project guidance, pinned issues, relevant open and closed issues, milestones, linked Projects and existing issue memberships. Check owner-level Projects for a matching unlinked project before creating one. A Project may span multiple repositories. Match by owner, scope, links and IDs, never just a title. Inspect enough pages to cover candidates and all existing membership. A partial list or permissions error cannot establish absence.
3. Use the approved project if known. If a read fails, resolve access before deciding to create anything. If there are competing records, incompatible visibility or unclear ownership, ask only for the missing decision. Do not merge boards, unpin other issues, publish private information, change access or reopen archived work on assumption.
4. Check permission to read and write Issues and Projects separately. For an owned private project, perform routine missing setup under the user's instructions. Review public roadmap changes with the owner before publishing. If repository settings are disabled, enable only the required features when authorized to administer those settings, then recheck. Otherwise report the exact permission or setting needed. Never request tokens in chat.

Useful discovery commands, with placeholders replaced only after confirming the target:

```sh
gh repo view OWNER/REPO --json nameWithOwner,visibility,isArchived,hasIssuesEnabled,hasProjectsEnabled,viewerPermission
gh issue list --repo OWNER/REPO --state all --limit 100 --json number,title,state,isPinned,url
gh project list --owner OWNER --closed --limit 100 --format json
gh project view NUMBER --owner OWNER --format json
gh project item-list NUMBER --owner OWNER --limit 100 --format json
```

These list limits are starting points. Increase them or paginate. Inspect repository links in GitHub or through the API. A repository feature flag alone does not establish that a Project exists.

## Keep each fact in one place

| Fact | Only home |
| --- | --- |
| Phases, their order and progress | Milestones, one per phase or release |
| Work and when it is done | Small issues, each in one milestone or labeled `unscheduled` |
| What is underway now | Project board, only where work runs in parallel. Otherwise open or closed |
| Purpose, phase links in order and owner decisions | Pinned roadmap, at most 250 words, with no task checklists or history |
| What happened, including each merge | Comments on the work issue |

Write each open milestone's description in this form. Finished milestones need no change.

```text
Outcome: the phone shows the same results as the desktop.

After: Desktop repairs

Finish when:
1. Every screen opens on a phone
2. Totals match the desktop on the same input
```

Use `After: none` for a phase that waits for nothing. Separate several titles with commas. Phases with the same predecessor can run together.

**Put work in the right phase.** Ask whether the phase could finish without the issue. If it could, move the issue later or mark it `unscheduled`. Otherwise add a line to its body naming the finish condition it serves, such as `Needed for: 2, because the totals differ today.` Record real dependencies with GitHub's “blocked by” link so that work placed before its prerequisite is detected. The approved plan settles the first placement. Ask the owner before moving work between phases when that changes what a release contains.

**Keep issues small.** Give each new deliverable its own issue that one or two pull requests can finish. Link it from any larger issue instead of adding it there as another checkbox. Checkboxes are for the steps inside one deliverable, so a step that belongs to an open issue stays in that issue. Leave existing large issues alone until part of one is about to start. Then propose moving that part, word for word, into its own issue.

**Record each merge.** Do this once, right after merging, on the work issue rather than the roadmap. If a comment already records it, add nothing. Do not post round summaries on work issues.

1. Comment with the pull request number, what changed and how it was checked.
2. Tick only the steps that evidence proves. A merge does not prove an installed or real-world check.
3. Close the issue when every step is done or moved with a link. The board follows automatically where that is set up. Otherwise update it.

In a pull request write `Closes #N` only if it finishes the issue. Otherwise write `Part of #N`.

Close a milestone only after its finish conditions are verified. An empty list of open issues is not enough.

Check the result with `python3 <sitrep>/scripts/phases.py --repo OWNER/REPO`. It is read-only and lists missing phases, missing conditions, likely misplaced work, recent merges missing from their work issue and records that disagree. It cannot judge whether a stated reason or a ticked step is true.

## Close a phase

Keep one roadmap issue for the life of the project and move it to the next phase. Do not number or date its title, and do not start a new one when a phase ends. The same steps apply each time. If another phase is running, let its work continue.

1. **Prove it.** Check each finish condition against the target branch and, where it matters, what is installed or delivered. One unproven condition keeps the phase open.
2. **Move what is left.** Give every open issue a later phase or `unscheduled`, with the reason. Ask the owner first when that changes what a release contains.
3. **Record the finish.** At the end of the milestone's description add the date, the exact version or commit, links to the evidence and the known limits. Then close it.
4. **Retire what expired.** List holds, permissions and project rules that ended with the phase. Ask the owner before removing any.
5. **Point the roadmap forward.** Update its current priority and phase links. Read it back and run the phase check.
6. **Test a fresh start.** Have a new chat, given only the roadmap, the project rules and the issues, state the goal, the current phase, the next action and the open decisions. Anything it cannot find exists only in the old chat, so write it down where it belongs. Then hand over to the new chat and stop using the old one.
7. **Agree the next phase.** Get the owner's yes on its outcome and finish conditions before starting its work, unless a standing approval already covers it.

## Repair only missing parts

- **Issues.** Maintain one short pinned roadmap per active project. Reuse the existing roadmap or let a small project's single work issue serve both roles. Record purpose, current priority, phase links in order and decisions needed. For a roadmap over its limit follow [roadmap cleanup](roadmap-cleanup.md). Pin it if needed. If pins are full, report the missing pin and leave other pins intact.
- **Work records.** Reuse matching issues before creating new ones. Include ownership, dependencies and checkable completion criteria under **Done when**. Keep unfinished items in the issue body. Use **Decisions needed** only for decisions reserved to the owner, with a recommendation and the project's decision label. Create missing milestones for the agreed phases only. Keep dated progress and failures in comments. Do not turn unapproved ideas into commitments.
- **Publishing.** Read every complete draft for sensitive details, including titles, links and attachments. Follow the applicable publication rules for issues and pull requests. Where the checked sender is required, use `gh private-post issue create --repo OWNER/REPO --title "TITLE" --body-file FILE` and the corresponding edit or comment command. Add `--milestone "TITLE"`, `--unscheduled` or `--roadmap` when creating an issue. The sender does not cover milestones, so check their titles and descriptions for private details yourself. If a required check is unavailable, stop that write. Re-read before editing to preserve concurrent changes. Use returned URLs and IDs for subsequent steps.
- **Project.** Reuse the correct board. If absent and work runs in parallel, create one private Project for the verified owner and verify its visibility before populating it. For both new and reused Projects, link the repository if that link is missing. Preserve existing visibility, custom fields, views and workflows. Add only missing roadmap and in-scope work issues by URL. Use the same live issues and existing status conventions. Never duplicate work as draft cards or create a parallel backlog. Respect existing automatic additions.

Run only the missing operations. Each line below is a separate option. NUMBER is the Project number for OWNER, ISSUE is the repository issue number, and REPO is the repository name alone in the link command.

```sh
gh issue pin ISSUE --repo OWNER/REPO
gh api repos/OWNER/REPO/milestones -f title="PHASE" -F description=@FILE
gh project create --owner OWNER --title "PROJECT TITLE" --format json
gh project link NUMBER --owner OWNER --repo REPO
gh project item-add NUMBER --owner OWNER --url ISSUE_URL --format json
```

## Verify and resume safely

Read the saved roadmap and work issues back. Verify pin, content, links, owner, Project visibility, repository association and membership by issue URL or node ID. Compare status with the issue and check for duplicates. A successful command alone is insufficient.

If interrupted or a write times out, query the affected object before retrying. Preserve confirmed changes. Reuse completed steps and report the exact unverified part. An unchanged repeat should perform zero writes, including duplicate comments. Return the verified links, what was created or reused and any blocker. For tracking-only or record-only requests stop here. Start no dependent work while a required recording step remains unverified.
