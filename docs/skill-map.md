# How the skills fit together

Solid arrows show the usual order. Dotted arrows show help you can call on when you need it. Any skill also works by itself. The maps show when to use each skill. They give no permission to act.

## Run a project

Talk to `director` directly to give orders and answer its questions. It leads each round. `advisor` is an optional side chat where you can think out loud without interrupting the work. It reads the director's chat and can pass on what you decide. Work starts only after you approve it through `execute`.

```mermaid
flowchart TD
    you([You]) <-->|orders and answers| director[director]
    you <-.->|think out loud| advisor["advisor<br/>Your side chat"]
    rules["project-rules<br/>Set up folders and rules"] --> director
    advisor <-.->|your wishes, its news| director
    director --> sitrep
    subgraph round [Each round]
        sitrep["sitrep<br/>Where do we stand?"] --> mobilize["mobilize<br/>What is the plan?"]
        mobilize -->|you approve| execute["execute<br/>Do the work"]
        execute --> testing["testing<br/>Would we catch a fault?"]
        testing --> reconcile["reconcile<br/>Is it really done?"]
        reconcile --> cleanup["cleanup<br/>Clear finished workspaces"]
        reconcile -->|when delivering| release["release<br/>Is it safe to deliver?"]
        release --> cleanup
    end
    cleanup -->|next round| sitrep
    director -.->|direction unsettled| horizon["horizon<br/>What are we missing?"]
    horizon -.-> mobilize
    advisor -.-> deliberate["deliberate<br/>Does this idea hold?"]
    horizon -.-> deliberate
    director -.->|new chat takes over| handoff[handoff]
```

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
