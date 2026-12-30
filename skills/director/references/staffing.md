# Assign agents

Reconnect to verified owners first. Respect approved scope, duration, deadlines, provider access and included capacity. Keep lead and worker limits distinct through planning and handoff. Staff ready independent work only. Give a short job to the lead who owns that area. If that lead is busy and the job is ready, propose a helper under them, never another lead.

## Provider choice

For new delegation with multiple eligible providers and no known split, show the chart and proposed tables first. Use the question tool or ask in chat if unavailable. Ask “What share of delegated agents should use Claude versus Codex?” Recommend one split with a reason, last. Include 50/50, 75/25 and custom without duplicates. Accept fractions or percentages in named order. Examples set no preference. Skip for solo work. Reuse the answer across rounds and handoffs until changed.

## Automatic allocation

- Target concurrent delegated headcount across leads, reviewers and helpers. Exclude the director. Preserve active owners and review independence. Count fixed agents once toward their provider minimum. Never create work to meet a target.
- Check provider eligibility for the entire assignment, including reviews. Count a required provider as fixed before applying the split. If no provider can cover a mixed task, separate the parts or hold it. Preserve access limits and independent review.
- At staffing changes run `python3 <director>/scripts/split.py --claude-share 3/4 --total 7 --codex-only 2 --claude-only 0` with actual values. This gives five Claude and two Codex. Rounding ties favor Codex. Explain deviations. Rebalance at natural boundaries.
- Choose supported model and thinking level by task before presenting, after selection, on task changes and before dispatch. Honor prescribed settings. Otherwise use medium, or low for mechanical checks. Go higher only when the owner asks for it for that work. An ambiguous or important task is not a reason by itself.

## Runtime verification

Pin exact settings for every assignment, helper and retry. Disable automatic fallback. Verify actual model and effort at admission, after interruption or continuation and at completion. Configuration alone is insufficient.

Reject mismatches and unverified results. For Claude, preserve the last trusted checkpoint, confirm the old writer stopped and reassign to verified eligible Codex. Have Codex redo or independently verify affected work. Replace invalid reviews with independent Codex review. Report the transfer and recalculate with this assignment fixed to Codex. If blocked or Codex is unverified, hold only that task and continue independent work.
