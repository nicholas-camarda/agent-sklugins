# Merge, build and delivery

## Merge queue

Inspect the live target, PR head, outstanding requirements, review findings, branch policy and dependencies. For each PR verify required checks recorded against the exact proposed commit, appropriate review and rechecks, meaningful behavioral evidence, integration with the current target and any applicable comparisons. Check exemptions and skips. A draft with everything satisfied should advance through the authorized project path. Explain any remaining hold. Never bypass a protection, rejection or private posting rule.

Re-read the PR and target before merging. If either changed, reassess the combined result and refresh invalid evidence. Use the required merge tool and verify the remote target contains the reviewed work. Re-evaluate dependent PRs after each merge. Record verified merges separately from release readiness. Deliver the required owner explanation after each merge.

When all requirements are met and standing permission applies, advance the draft, merge and continue through the authorized delivery stages without another prompt. Keep a dated reason, owner and next check for each hold. Apply the hold test below to each one. Resolve a failed check within the assignment. Distinguish proof needed before distribution from checks possible only on an installed candidate. Escalate an actual conflict rather than waiving a prerequisite or waiting silently.

After verifying the merge, update dependent branches, resolve any conflicts with the builders, refresh affected checks and verify issue updates. Apply [cleanup](../../cleanup/SKILL.md) under the project's authority before closing the merge task. Preserve the active release workspace and evidence required for recovery.

## Keep work moving

Separate three stages. *Merged* work is on the main branch. An *internal build* goes only to the owner or existing approved testers so they can try it. A *release* is a finished version. Use the project's rules for each stage. Without project rules, propose these to the owner. They grant no permission to build or distribute.

- **Internal build.** Build only from a commit on the main branch, at the project's agreed pace. Leave unfinished work out and never wait for it. Require the project's checks for internal builds, not its full release audit.
- **One version.** What people run and what main holds must not drift apart, or every fix has to fit two versions. Merge first, then build. A hold that keeps work off main also keeps it out of builds. If the owner approves one build from another branch to try something, merge or drop that work within a day and before the next build, and start nothing else from that branch. If the hold is what prevents the merge, ask the owner that day to lift it or drop the work.
- **Branch check.** Run this before each build, at the start of each round and daily during ongoing work, after `git fetch`, with the project's own main branch:

  `git for-each-ref --no-merged=origin/main --format='%(ahead-behind:origin/main) %(committerdate:short) %(refname:short)' refs/heads refs/remotes/origin | sort -rn | head -15`

  Each line gives the changes main lacks, the changes the branch lacks, the last date and the name. Explain any branch that is far ahead, has fed a build or has other branches growing from it. Squashed or abandoned branches can appear too. If a build came from work that main lacks, tell the owner the same day in plain words and bring the two together before any other work except an urgent safety repair.
- **Hold test.** Hold an internal build only for a failed required check, something worse than the version its users have now, or a risk of data loss, privacy exposure or a harmful calculation. If the installed version already has that risk, waiting may not protect anyone. Ask the owner the same day. List every other known problem with the build.
- **Loops and conflicts.** Look for a check that needs the build it blocks, two holds that wait on each other and two rules that cannot both be met. Tell the owner the same day, with the smallest decision that breaks the deadlock.
- **Slow checks.** Give the expected time of each required check. When one repeats unchanged work or holds up the queue, find the cause with [Testing](../../testing/SKILL.md) and never drop the check to save time.
- **Waiting work.** Report how long each draft has been open. Past the project's limit, merge it, split it or name the one thing it needs and from whom.

Start each delivery report with what the owner can open now and what to try, then the next build, then any decision needed. Ask for decisions directly. A question left in an issue comment has not been asked.

## Candidate and distribution

Maintain one entry per supported platform on the existing delivery issue. Record the approved route, previously working features, target revision, build or package identity, delivered version, observed installation, verification and next action. Keep each platform updated by its current authorized route while another route is being prepared. Isolate unrelated blockers. Coordinate coupled clients, shared contracts and incompatible upgrades.

For a route change first demonstrate equivalent behavior, data ownership, storage isolation, sign-in, synchronization, calculation parity and recovery in isolation. Test interruption, older readers and rollback with new writes. Require an authorized cutover with only one updater and writer per target. Never run competing installers.

- Compare the proposed source with the version installed on each target now and the last distributed build. Confirm the features, dependencies and fixes meant for this build are present. Investigate anything the user would lose. List a feature seen only in an older replaced build as missing. It does not hold an internal build. Never infer equivalence from build numbers alone.
- Freeze the source revision, version, build identifier, artifact identity, audience and channel. For every build verify privacy, signing, upgrade compatibility and protection of saved data as applicable. For a release also verify the required independent audit, fault tests and recovery evidence. If the candidate changes, issue a distinct identity and repeat affected checks before proceeding. Preserve earlier evidence.
- Before live changes prove the approved recovery path protects unsynced writes and credentials. Stop on possible data loss, identity change or missing recovery evidence. Never switch deployment channels to work around a delay. No parallel writers to one installation.
- Verify provider acceptance, availability to the authorized audience, installed version, normal launch and changed workflows separately for each target. Distinguish simulator evidence from physical checks. On an unexpected replacement or failure, hold affected rollout, preserve state and identify the installed build and last known working behavior. Never reinstall, erase or roll back without appropriate authority.
