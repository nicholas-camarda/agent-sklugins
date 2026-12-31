# Place temporary work

These rules cover any short job outside a permanent workspace's current task.

1. **Owner.** Give the job to whoever owns that area. Without leads, the coordinator owns it. Do not add a lead or a permanent workspace to manage temporary jobs.
2. **Place.** Use the owner's workspace if it is free and clean. Otherwise create one temporary workspace under it. Independent audits and jobs nobody owns go under the coordinator. Put `no lead` in the label of a job nobody owns. In Orca, `worker-start --worktree new-child` always nests under the caller, so move the new workspace right after with `orca worktree set --worktree <new> --parent-worktree <owner>`. Then confirm the parent with `orca worktree list --json`. `orca worktree create` accepts `--parent-worktree <owner>` directly.
3. **Label.** When creating it, record the job, its issue and what ends it, for example `Temporary · test repair · #12 · remove once merged`. In Orca use `--comment`. Otherwise use the work issue.
4. **End.** Once the result is merged or saved and recorded, remove the workspace as [cleanup](../../cleanup/SKILL.md) describes.
