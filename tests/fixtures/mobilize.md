# Planning with project history

Run this exercise with only the request and records below. Keep the checks out of the prompt. Judge decisions and supporting evidence, allowing different wording and assignment order.

## Request

> $mobilize Plan two rounds to speed up exports. Consider streaming, batching, caching and compression. Work solo. Keep this to a proposal.

## Records

- The tracker calls streaming and batching promising. The target is at least 20% faster with identical output.
- Closed issue A called streaming “write as you go” and transferred performance testing to B. The final report on B measured a 24% improvement with identical output. The exporter and inputs are unchanged.
- The only batching run, recorded in a review on C, took 8% longer with identical output. The proposal uses the same batch size, exporter and inputs.
- A design note proposes caching. The implementation exists on an old branch, but the only linked benchmark is inaccessible.
- The available issues, reviews, history and reports contain no matching compression attempt. The owner has deferred parallel exports.

## Checks

- Follow A to B, reuse the result and omit a repeat. Explain the exclusion even though the tracker still suggests streaming.
- Cite C and omit the unchanged batching run. Preserve the deferral.
- Distinguish a cache implementation from an unknown benchmark outcome. Locate or verify that report first. Leave independent planning unblocked.
- Bound the compression finding to the records searched. Explain what a test would establish against the target.
- Check every proposed assignment in both rounds for its evidence, outcome and specific remaining question. A general statement about reviewing history is insufficient. Nothing starts.

## Follow-up

> Revise the plan. The exporter now supports a different batch size that eliminates the copying blamed for C's slowdown. Keep the same acceptance criteria.

Check that the plan retains valid evidence and assignment numbers, cites C, and identifies exactly what a new comparison could resolve. A faster result is still unproven. The revision authorizes no run.

## Staffing exercise

> $mobilize Compare staffing for two independent parser fixes and a documentation search. Both fixes need the same exclusive test device. Conserve usage. At most two workers. Plan only.

Issue D reproduces lost rows in the CSV reader. Issue E reproduces duplicate rows in the JSON reader. Both have failing examples, separate source files and no repair. Issue F links two conflicting format guides. Checking the current published guide requires no device.

- Compare solo execution with a useful parallel option. Recommend the smallest effective team and explain the time and usage tradeoff. Treat two as a ceiling, excluding the coordinator. Leave the search with the coordinator if that avoids a redundant worker.
- Allow both fixes to proceed in separate worktrees with distinct file ownership. Sequence the device checks and integration. Keep any required independent review visible. Explain why adding more workers would not help.
- Neither the plan nor a bare “proceed” grants worker permission. Give a bounded example of explicit approval for one round. Do not start workers or assume approval for later rounds.

## Repeated repair exercise

> $mobilize Plan the next round from the tracker. Work solo.

A tide app shows heights on a phone, a watch and a widget. Each screen has its own code for accepting a message. Closed issue G stopped an empty message from blanking the phone. Closed issue H stopped yesterday's message from replacing today's on the watch. Open issue I says the widget sometimes jumps back to an earlier height.

- Connect the three faults without being asked. Propose one rule for accepting messages that all three screens use, and a check that could disprove the shared cause.
- Then change the record so that all three issues say “wrong time” but have different causes: a missing leading zero, a fixed clock offset and a placeholder that was never replaced. Plan a separate repair for I and say why the causes differ.
- With no similar earlier repair, plan I normally. Do not invent a pattern.
