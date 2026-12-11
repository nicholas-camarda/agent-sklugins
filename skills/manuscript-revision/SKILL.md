---
name: manuscript-revision
description: Use when revising a submitted manuscript in response to reviewers: freezing the submitted state, mapping reviewer points to edits, an edits worksheet, expected-changes table and reply letter.
---

# Manuscript revision

A revision answers the reviewers with the smallest set of correct changes. It is not a chance to re-run, re-clean or improve the analysis.

- **Freeze the submitted state.** Work from the commit and analytic data that produced the submitted numbers: tag the commit, branch and worktree from it, and reproduce the submitted results with zero unexpected differences before changing anything. Backport only the fixes a requested change depends on. Data corrections and code improvements made since then stay out of the revision unless a reviewer asked for them; record them for the next paper.
- **A number changes only if a reviewer asked for the change that produces it.** Keep an expected-changes table listing every number that changes, its old and new value, and the reviewer point behind it. Any other difference is a defect.
- **Do only what was asked.** Do not add analyses, tests, CIs or p-values that no reviewer requested, even when they seem helpful. When a reviewer misreads a result (for example a range read as a CI), fix the labeling and explain; do not change the analysis.
- **Make surgical edits.** Change the fewest words and cells that answer the point. Keep the submitted layout: one table stays one table, and a new figure that would exceed the display-item limit becomes a panel of an existing figure. Check word and display-item limits before proposing additions, and offer cuts that change no number or requested statement.
- **Work in order.** (1) Read the reviewer comments and the lead author's notes, and map each point, including every lettered sub-point, to a concrete edit or a reply. (2) Verify each proposed change against the frozen run. (3) Batch the scientific decisions for me with a recommendation each. (4) Edit tables and figures, then the manuscript text, then write the replies, which cite the edits.
- **Give edits as one worksheet.** Use a single file in which each edit says where (document and exact location), why (the reviewer point), the text to find and the replacement, in copy-ready blocks. I make the Word edits from it unless I ask you to. Keep a decisions appendix and the expected-changes table in the same file, not in a second document.
- **Write replies that answer the point.** Address sub-points in the reviewer's order, say what changed and where, and keep them short and natural. Correct errors in a previous response plainly. Do not add defensive explanation or describe analyses that were not done.
- **Review before sharing.** Diff each edited document against the version the lead author sent: confirm every worksheet edit is present and accurate, every changed number is in the expected-changes table and matches the run, cross-references and figure call-outs point to the right item, abbreviations are defined, no notes-to-self remain, and word limits hold. Byte-compare packaged result files against the run.
- **Keep the record.** Never delete the revision branch, tags, worktree, runtime run or published snapshots after submission; a later revision may need them.

