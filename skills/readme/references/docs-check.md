# Check docs against the code

Use this when the question is whether the README or `docs/` still match the project, or when paths in them are broken or point to one person's machine. Start read-only.

1. Run `python <this skill's folder>/scripts/check_docs.py /path/to/repo`. It reads README, CONTRIBUTING, CHANGELOG and SECURITY files and `docs/`. It reports private paths, links and anchors that would not work in a fresh copy, and options given to the project's own commands that no code defines. It changes nothing.
2. Check by hand what the script cannot. Read the commands, settings, defaults, file names and outputs the docs describe, and compare each with its source. When they disagree, trust the option parser, the settings file or `--help` first, then generated docs, then prose.
3. Classify each path that needs attention:
   - **Broken in the repository.** The target is missing or moved. If several files could be the target, show them and ask.
   - **Works on one machine only.** Use a relative link for a file in the repository. For anything outside it, name an environment variable, a setting or a placeholder such as `/path/to/data`.
   - **Output or example.** It is not expected in a fresh copy. Leave it.
   - **Outside the repository.** Say that it could not be checked.
4. Report each problem with its file and line, the evidence, what it does to a reader and the smallest correction. Show the exact text before and after.
5. Edit only what the user approved or asked to have fixed. Read the whole line first, because a path may sit inside a command that depends on an earlier `cd`. Never replace a path only because it is absolute. Run the script again and read the diff.

Private paths may stay in `AGENTS.md` and other files that are not public.

## What the script does not see

- Settings, defaults and file names mentioned in text or code. Only real links are followed.
- Options in a sentence outside code formatting, short options such as `-y`, and commands started by a tool it does not know, such as a cluster launcher.
- An option that belongs to another command in the same repository, or that appears only in a usage message or a call to another tool.
- A command installed under a name from anything but `pyproject.toml`.
- Files it lists as `not-checked`: other formats, linked files and files it cannot read. It skips folders named `archive`, `internal`, `private`, `vendor`, `tests` or `fixtures`.
- Links into a Git submodule, which it reports as broken.
