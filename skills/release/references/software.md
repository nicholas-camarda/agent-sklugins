# Merge, build and delivery

## Merge queue

Inspect the live target, PR head, outstanding requirements, review findings, branch policy and dependencies. For each PR verify required checks recorded against the exact proposed commit, appropriate review and rechecks, meaningful behavioral evidence, integration with the current target and any applicable comparisons. Check exemptions and skips. A draft with everything satisfied should advance through the authorized project path. Explain any remaining hold. Never bypass a protection, rejection or private posting rule.

Re-read the PR and target before merging. If either changed, reassess the combined result and refresh invalid evidence. Use the required merge tool and verify the remote target contains the reviewed work. Re-evaluate dependent PRs after each merge. Record verified merges separately from release readiness. Deliver the required owner explanation after each merge.

When all requirements are met and standing permission applies, advance the draft, merge and continue through the authorized delivery stages without another prompt. Keep a dated reason, owner and next check for each hold. Resolve a failed check within the assignment. Distinguish proof needed before distribution from checks possible only on an installed candidate. Escalate an actual conflict rather than waiving a prerequisite or waiting silently.

After verifying the merge, update dependent branches, resolve any conflicts with the builders, refresh affected checks and verify issue updates. Apply [cleanup](../../cleanup/SKILL.md) under the project's authority before closing the merge task. Preserve the active release workspace and evidence required for recovery.

## Candidate and distribution

Maintain one entry per supported platform on the existing delivery issue. Record the approved route, previously working features, target revision, build or package identity, delivered version, observed installation, verification and next action. Keep each platform updated by its current authorized route while another route is being prepared. Isolate unrelated blockers. Coordinate coupled clients, shared contracts and incompatible upgrades.

For a route change first demonstrate equivalent behavior, data ownership, storage isolation, sign-in, synchronization, calculation parity and recovery in isolation. Test interruption, older readers and rollback with new writes. Require an authorized cutover with only one updater and writer per target. Never run competing installers.

- Compare the proposed source with both the last distributed build and the last verified working installation. Confirm all intended features, dependencies and fixes are present, including previously tested changes absent from the default branch. Investigate any regression or downgrade. Never infer equivalence from build numbers alone.
- Freeze the source revision, version, build identifier, artifact identity, audience and channel. Verify required independent audit, fault tests, privacy, signing, upgrade compatibility, persisted data and recovery evidence as applicable. If the candidate changes, issue a distinct identity and repeat affected checks before proceeding. Preserve earlier evidence.
- Before live changes prove the approved recovery path protects unsynced writes and credentials. Stop on possible data loss, identity change or missing recovery evidence. Never switch deployment channels to work around a delay. No parallel writers to one installation.
- Verify provider acceptance, availability to the authorized audience, installed version, normal launch and changed workflows separately for each target. Distinguish simulator evidence from physical checks. On an unexpected replacement or failure, hold affected rollout, preserve state and identify the installed build and last known working behavior. Never reinstall, erase or roll back without appropriate authority.
