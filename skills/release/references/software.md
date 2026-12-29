# Merge, build and delivery

## Merge queue

Inspect the live target, PR head, outstanding requirements, review findings, branch policy and dependencies. For each PR verify required checks recorded against the exact proposed commit, appropriate review and rechecks, meaningful behavioral evidence, integration with the current target and any applicable comparisons. Check exemptions and skips. A draft with everything satisfied should advance through the authorized project path. Explain any remaining hold. Never bypass a protection, rejection or private posting rule.

Re-read the PR and target before merging. If either changed, reassess the combined result and refresh invalid evidence. Use the required merge tool and verify the remote target contains the reviewed work. Re-evaluate dependent PRs after each merge. Record verified merges separately from release readiness. Deliver the required owner explanation after each merge.

## Candidate and distribution

- Compare the proposed source with both the last distributed build and the last verified working installation. Confirm all intended features, dependencies and fixes are present, including previously tested changes absent from the default branch. Investigate any regression or downgrade. Never infer equivalence from build numbers alone.
- Freeze the source revision, version, build identifier, artifact identity, audience and channel. Verify required independent audit, fault tests, privacy, signing, upgrade compatibility, persisted data and recovery evidence as applicable. If the candidate changes, issue a distinct identity and repeat affected checks before proceeding. Preserve earlier evidence.
- Before live changes prove the approved recovery path protects unsynced writes and credentials. Stop on possible data loss, identity change or missing recovery evidence. Never switch deployment channels to work around a delay. No parallel writers to one installation.
- Verify provider acceptance, availability to the authorized audience, installed version, normal launch and changed workflows separately for each target. Distinguish simulator evidence from physical checks. On an unexpected replacement or failure, hold affected rollout, preserve state and identify the installed build and last known working behavior. Never reinstall, erase or roll back without appropriate authority.
