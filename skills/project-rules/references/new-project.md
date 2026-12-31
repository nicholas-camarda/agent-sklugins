# Set up a new project or check its folders

The script creates the usual layout and lists where an existing project differs. It adds only what is missing. It never changes, moves or replaces a file that is already there.

| Part | What it is |
| --- | --- |
| `~/Workspaces/<name>/` | The project folder, which is also the Git repository |
| `runtime/`, `archive/`, `manifest.yaml` | Generated work, inactive history and the record of where things live. Never in Git. |
| `AGENTS.md`, `CLAUDE.md` | Short starting instructions for agents. `CLAUDE.md` only points to `AGENTS.md`. Never in Git. |
| `.gitignore` and the shared commit check | Both keep the files above out of Git. The commit check also refuses data files. |
| `Project Vault/<category>/<name>/` | Raw data and reviewed records. Research projects get `raw`, `documents`, `outputs`, `posters`, `presentations`, `references` and `archive`. Others get `data/raw` and `outputs`. |

## New project

1. Settle three things from the request, and ask only for what is missing: a short name in lowercase with hyphens, the Project Vault category or that the project is local only, and whether it needs its Vault folders now. It does if raw data or documents already exist. Otherwise the location is only recorded.
2. Preview it. Run the script without a category to see which ones exist.

   ```bash
   python3 <project-rules>/scripts/new_project.py NAME --category "CATEGORY" --vault-folders
   python3 <project-rules>/scripts/new_project.py NAME --local-only
   ```

3. A clear request to set the project up covers running it again with `--apply`. Show the preview and wait if the user asked for a plan, the folder already holds files, or anything is listed under “Needs your attention”.
4. Fill in `AGENTS.md` with “Draft or update” in the skill. Leave out what is not known yet. Do not invent a study question, command or data source.
5. Do not create a GitHub repository, move data or copy anything into Project Vault as part of setup. Offer a private repository, and phases and a roadmap through `execute`, as separate next steps.

If the request disagrees with an existing project, such as a different category, it changes nothing and says why. When Vault folders are added later, update the status in `manifest.yaml` as it asks. If it stops partway, fix the cause it names and run the same command again. It continues from there.

## Existing project

Run it without `--apply` and report what it lists. Exit status 1 means something differs, which is not always wrong. An older project may keep its own Project Vault folders or commit check on purpose. Propose changes to files that are already there as ordinary edits, and never rename or move Vault folders to match.
