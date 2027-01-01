# More skill maps

The main map, for running a project, is in the [README](../README.md#how-a-project-runs).

Solid arrows show the usual order. Dotted arrows show help you can call on when you need it. Any skill also works by itself. The maps show when to use each skill. They give no permission to act.

## Question something

Start from what you doubt.

```mermaid
flowchart LR
    doubt([What do you doubt?])
    doubt -->|one idea, plan or claim| deliberate[deliberate]
    doubt -->|what nobody has thought of| horizon[horizon]
    doubt -->|the whole approach| advisor[advisor]
    doubt -->|work reported as finished| reconcile[reconcile]
    doubt -->|an analysis| partner[research-partner]
    doubt -->|a published paper| journal[journal-club]
    doubt -->|whether tests catch faults| testing[testing]
    doubt -->|rules that hold work up| rules[project-rules]
```

## From papers to a submitted manuscript

```mermaid
flowchart TD
    journal["journal-club<br/>Understand the papers"] --> analysis([Your analysis])
    analysis --> workbook["diagnostics-workbook<br/>Record the checks"]
    workbook --> partner["research-partner<br/>Would a reviewer accept it?"]
    partner -->|fix and recheck| analysis
    partner -.->|docs in doubt| readme["readme<br/>Do the docs match?"]
    partner --> release["release<br/>Is the package ready?"]
    release --> submitted([Submitted])
    submitted --> revision["manuscript-revision<br/>Answer the reviewers"]
    revision --> release
```
