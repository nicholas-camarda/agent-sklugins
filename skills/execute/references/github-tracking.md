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

## Repair only missing parts

- **Issues.** Maintain one short pinned roadmap per active project. Reuse the existing roadmap or let a small project's single work issue serve both roles. Record purpose, current priority, next outcomes, readiness criteria and links to work. Pin it if needed. If pins are full, report the missing pin and leave other pins intact.
- **Work records.** Reuse matching issues. Create separate work issues for independently deliverable work when needed. Include ownership, dependencies and checkable completion criteria under **Done when**. Keep unfinished items in the issue body. Use **Decisions needed** only for decisions reserved to the owner, with a recommendation and the project's decision label. Use milestones for agreed release scope. Keep dated progress, failures, pull requests and merges in the issue log. Do not turn unapproved ideas into commitments.
- **Publishing.** Read every complete draft for sensitive details, including titles, links and attachments. Follow the applicable publication rules for issues and pull requests. Where the checked sender is required, use `gh private-post issue create --repo OWNER/REPO --title "TITLE" --body-file FILE` and the corresponding edit or comment command. If a required check is unavailable, stop that write. Re-read before editing to preserve concurrent changes. Use returned URLs and IDs for subsequent steps.
- **Project.** Reuse the correct board. If absent, create one private Project for the verified owner and verify its visibility before populating it. For both new and reused Projects, link the repository if that link is missing. Preserve existing visibility, custom fields, views and workflows. Add only missing roadmap and in-scope work issues by URL. Use the same live issues and existing status conventions. Never duplicate work as draft cards or create a parallel backlog. Respect existing automatic additions.

Run only the missing operations. Each line below is a separate option. NUMBER is the Project number for OWNER, ISSUE is the repository issue number, and REPO is the repository name alone in the link command.

```sh
gh issue pin ISSUE --repo OWNER/REPO
gh project create --owner OWNER --title "PROJECT TITLE" --format json
gh project link NUMBER --owner OWNER --repo REPO
gh project item-add NUMBER --owner OWNER --url ISSUE_URL --format json
```

## Verify and resume safely

Read the saved roadmap and work issues back. Verify pin, content, links, owner, Project visibility, repository association and membership by issue URL or node ID. Compare status with the issue and check for duplicates. A successful command alone is insufficient.

If interrupted or a write times out, query the affected object before retrying. Preserve confirmed changes. Reuse completed steps and report the exact unverified part. An unchanged repeat should perform zero writes, including duplicate comments. Return the verified links, what was created or reused and any blocker. For tracking-only or record-only requests stop here. Start no dependent work while a required recording step remains unverified.
