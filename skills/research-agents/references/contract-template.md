# Research Repository Guidelines

## Project Structure

- Source code: `[verified path and responsibilities]`
- Documentation and analysis specifications: `[verified path]`
- Tests and validation: `[verified path]`
- Runtime/intermediate artifacts: `[verified path and output boundary]`
- Durable reviewed outputs: `[verified path and publication boundary]`

## Workspace and Recovery (overrides only)

- Canonical checkout: `[verified path]`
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

- Result-family map: `[verified scientific families -> workbook paths (00_General/diagnostics.xlsx, <goal>/supporting/diagnostics.xlsx)]`
- Generation command: `[verified entry point]`
- Project-specific sheets or exceptions: `[verified, e.g. a goal with no Record_Issues sheet and why]`
- Sheet order, content and sharing rules follow the `diagnostics-workbook` skill; do not restate them here.

## Validation

Report the checks that are relevant to this project:

- keys, duplicates and unit denominators;
- dates, event/censoring relationships and impossible values;
- missingness and exclusions;
- endpoint/prevalence or competing-event overlap;
- model/data/label alignment;
- output names, paths, row counts and visual properties;
- reproducibility inputs such as source revision, configuration and environment.

## Runtime Pitfalls

- `[verified runtime side effects or platform hazards]`
- `[verified artifact-routing hazards]`
- `[verified failure modes that must remain explicit]`
