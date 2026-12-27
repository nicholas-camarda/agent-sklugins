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
