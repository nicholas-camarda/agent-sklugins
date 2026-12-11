# Research Repository Guidelines

## Project Structure

- Source code: `[verified path and responsibilities]`
- Documentation and analysis specifications: `[verified path]`
- Tests and validation: `[verified path]`
- Runtime/intermediate artifacts: `[verified path and output boundary]`
- Durable reviewed outputs: `[verified path and publication boundary]`

## Workspace and Recovery

- Canonical checkout: `[verified path]`
- Worktree location: `[verified path or explicit rule]`
- Disposable scratch: `[verified path]`
- Recovery/archive policy: `[verified rule]`
- Generated artifacts must not be written to: `[verified paths]`

## Execution and Dependencies

- Primary command: `[verified command]`
- Required inputs: `[verified source and authorization]`
- Runtime/environment: `[verified dependency and activation rule]`
- Entry points and execution order: `[verified scripts and sequence]`
- No silent fallback, guessed input, or hidden working-directory assumption.

## Scientific Scope

- Study unit and linkage keys: `[verified definitions]`
- Primary cohort or population: `[verified definition]`
- Target estimand or prediction target: `[verified target, or state unresolved]`
- Claim types allowed: `[descriptive / associational / causal / predictive]`
- Endpoint, censoring and timing limits: `[verified definitions and uncertainty]`
- Non-goals and unavailable variables: `[verified scope boundaries]`

## Data and Output Handling

- Raw-data location and access boundary: `[verified rule]`
- Identifier and PHI handling: `[verified rule]`
- Dataset dictionary: `[verified path and structure; distinguish raw storage type, analytical role, observed levels, missingness and verified reference/zero coding]`
- Output formats and resolution: `[verified rule]`
- Provenance and reproducibility records: `[verified rule]`
- Publication/export boundary: `[verified rule]`

## Deliverable Diagnostics

- Accepted result-family map and generation command: `[verified scientific families, associated tables/figures, workbook paths and entry point]`
- Use one Excel (`.xlsx`) diagnostic workbook shared by related table/figure deliverables per scientific result family. Consolidate related families where appropriate; use the goal's single `supporting/` folder and `00_General/` for shared cohort evidence. Keep principal tables/figures; consolidate covered technical tables into workbooks rather than duplicating exports. Avoid deeper folders.
- Use named sheets for:
  - **Specification_Coding:** question, estimand, analysis unit, endpoint/time origin, formula, method/CI, reported effect measure and units, contrast direction/reference, plain-language interpretation, coding and verified reference levels as applicable.
  - **Denominators_Flow:** applicable initial, eligible and fitted units/events; exclusions/reasons and reconciliation to displayed denominators.
  - **Assumptions_Diagnostics:** applicable checks, observed evidence, assessment status and interpretation; distinguish scientific assumptions from execution/export checks.
  - **Warnings_Limitations:** estimation/export warnings, unresolved definitions, unassessed assumptions and reporting limits.
  - **Artifacts_Provenance:** related artifact paths, run ID, verified row counts/dimensions/resolution/checksums as applicable, and reference to the shared provenance/run record.
- Generate companions reproducibly from the same run's aggregate result objects and verified export metadata, using a standard Excel writer and small explicit reporting calls. Keep workbooks in runtime and preserve project-specific definitions/privacy; do not export patient records, identifiers, individual residuals or fitted objects.
- Leave unperformed checks unassessed and explain inapplicable checks. Execution success does not establish scientific validity; do not infer clinical definitions, impose generic thresholds or rescue failing models.
- Verify workbook sheets/values, denominator/coding reconciliation, artifact/run mapping, export metadata and privacy. Missing required companions/evidence or failed exports prevent verified full-run completion; do not emit successful empty/partial substitutes. Record rendered readability review separately.

## Validation

Report the checks that are relevant to this project:

- keys, duplicates and unit denominators;
- dates, event/censoring relationships and impossible values;
- missingness and exclusions;
- endpoint/prevalence or competing-event overlap;
- model/data/label alignment;
- output names, paths, row counts and visual properties;
- reproducibility inputs such as source revision, configuration and environment.

## Documentation and Review

- README describes current verified behavior only.
- Private interpretation and sensitive paths remain in local instructions.
- Evidence, inference and speculation are labeled separately.
- Changes to this contract require a reviewable diff and source-backed validation.

## Runtime Pitfalls

- `[verified runtime side effects or platform hazards]`
- `[verified artifact-routing hazards]`
- `[verified failure modes that must remain explicit]`
