---
name: diagnostics-workbook
description: Use when building, reviewing or sharing a diagnostics.xlsx workbook (or Record_Issues sheet) for a research analysis goal, or deciding which diagnostic checks and figures a result needs.
---

# Diagnostics workbooks

Diagnostics let a reviewer, collaborator or I check how each result was produced, and whether its assumptions hold, without opening the code or the patient data. They are technical evidence for the paper's results, not paper outputs.

- **Location.** Use one `diagnostics.xlsx` per goal in that goal's `supporting/` folder, plus `00_General/diagnostics.xlsx` for shared cohort, cleaning, missingness and validation evidence. Diagnostic figures (for example proportional hazards, functional form and influence plots) go in the same `supporting/` folder with subgoal-letter prefixes. Do not scatter separate diagnostic TSVs, and do not duplicate principal tables.
- **Sheet order.** Start with `Specification_Coding`: the method, estimand, effect measure, units, contrast direction or reference level, and a plain-language interpretation, checked against the fitted model and the displayed result. Follow with `Denominators_Flow`, then the method-specific sheets grouped by subgoal, then `Warnings_Limitations`, and end with `Artifacts_Provenance`.
- **Sheet contents.**
  - `Specification_Coding`: question, estimand, analysis unit, endpoint and time origin, formula, method and CI, effect measure and units, contrast direction or reference level, plain-language interpretation, verified coding.
  - `Denominators_Flow`: initial, eligible and fitted units and events; exclusions with reasons; reconciliation to every displayed denominator.
  - Method-specific sheets: the applicable checks, the observed evidence, a status and what it means for the result; keep execution and export checks apart from scientific assumptions.
  - `Warnings_Limitations`: estimation and export warnings, unresolved definitions, unassessed assumptions, reporting limits.
  - `Artifacts_Provenance`: related artifact paths, run ID, verified row counts, dimensions, resolution or checksums, and the run record reference.
- **Content.** Include the checks that fit the method and could change how a result is read. For survival analyses: numbers at risk, censoring and support at each reported horizon. For regression: complete-case counts, sparse cells, term-level and global proportional hazards evidence, functional form and influence. For resampling: replicate count, seed and failed draws. Also include missingness handling and sensitivity results. Add a check because it informs interpretation, not to look thorough.
- **Status.** Give every check a result and a status: no concern, concern, not assessed or not applicable, with a reason. A check that was not run must never look as if it passed. Keep execution and export checks separate from scientific assumptions.
- **Readability.** A sheet should be understandable on its own. Use plain-language column names with units, sensible rounding, one frozen header row, and readable widths with wrapped text. If a workbook grows past about a dozen sheets, combine related sheets or split the family.
- **Skipped analyses.** If an analysis is skipped (for example too few events to fit a model), record why in the workbook rather than leaving it silently absent.
- **Generation.** Build workbooks in the pipeline from the same run's result objects, using a standard writer (openxlsx in R). Reference the run record by run ID rather than copying provenance into each workbook. Read each workbook back and reconcile its values with the principal tables. A failed analysis fails the run; it must not produce an empty or partial workbook.
- **Record-level issues.** Each diagnostics workbook may include a `Record_Issues` sheet. It lists the records that were excluded, dropped from a model, missing a value, or flagged as inconsistent or implausible in that goal's analysis. This is for debugging and for explaining to collaborators why specific patients are absent or handled differently. Each row is one record and one issue, with:
    - the identifiers needed to find the record (patient key, eye or other unit, index date);
    - the step where it was excluded or flagged, and the reason;
    - the field and its current value;
    - only the characteristics needed to understand or resolve the issue, not the full data row.

  Row counts on this sheet must reconcile with the `Denominators_Flow` counts. Never include individual residuals, fitted model objects or full patient rows.
- **Sharing.** A workbook with a `Record_Issues` sheet contains identifiers. Published outputs in the Project Vault include it, because it is needed to interpret the results; share it with collaborators who already have access to the study data. It never goes to Git, public documentation or public repositories.

