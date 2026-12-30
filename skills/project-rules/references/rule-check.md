# Check whether the rules work together

Read-only. Read every layer the agents follow: the global instructions, the project file and any nested ones, the private director profile, skills the rules name, and holds recorded in the roadmap, issues and open pull requests. Note which layer wins. Then look at what is really waiting: open drafts and their age, the last merge and the last delivered build. A rule matters most when real work is stuck behind it.

Answer all four questions. Say “none found” where that is the answer.

1. **Which rules contradict each other?** Look for two rules that cannot both be met, such as “compare with the full record” beside “never open part of the record”. Look also for the same rule stated differently in two layers.
2. **Which rules can leave work waiting forever?** Trace what each required step needs, and what that needs in turn. Look for:
   - a circle, such as a build that waits for a check which needs the build
   - a condition nobody owns, or whose finish line is undefined, such as “resolve all blockers”
   - a wait for every unfinished item instead of the ones that matter
   - a question to the owner recorded somewhere they were not asked
3. **Which holds are out of date?** Run `python3 <project-rules>/scripts/rule_ends.py --project FOLDER --repo OWNER/REPO` for lines whose labeled end has passed. Then look for temporary lines without a label: one-time permissions, finished issues and pull requests, past dates and closed phases. For each hold find who set it, when, why and what would clear it. Check whether the reason still applies to the version in use now. Say “unknown” when the record does not show who set it. Never present an agent's hold as the owner's decision. Do not propose lifting a hold whose reason you could not find. Leave the held item out so other work can move, and ask what the hold protects.
4. **Which rules can be shorter or go?** Find repeats of the global instructions, rules replaced by later ones, one-time instructions left standing and passages that say the same thing twice.

## Report

Start with one plain sentence on what is slowing the work most, or say that the rules are not the cause. Slow work can also come from failing checks, limits or stopped sessions. Then list findings by how much real work each one holds up:

| Problem | The rules, quoted with their location | What it holds up now | Smallest change | What protection remains or is lost |
| --- | --- | --- | --- | --- |

Separate a deadlock seen in current work from one that is only possible. Do not call a strict rule a fault because it is slow. For rules on safety, privacy, data loss, scientific validity or sealed data, keep the protection and change only the part that causes the deadlock. If that is impossible, state what would be lost and leave the choice to the owner.

If the rules are not holding up real work, say so, answer the four questions in a line each and stop. Do not look for improvements to justify the check or propose a diff. Otherwise end with the proposed wording as a diff, limited to the findings in the table, and one question asking for approval.
