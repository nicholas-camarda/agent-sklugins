# Check docs against the code

Use this when the question is whether the README or `docs/` still match the project, or when paths in them are broken or point to one person's machine. Start read-only.

1. Run `python <this skill's folder>/scripts/check_docs.py /path/to/repo`. It reports private paths, links and anchors that do not resolve, and options given to the project's own scripts that no code defines. It changes nothing.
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

- Settings and option names mentioned without a script on the same line, and options on a continued line.
- An option that belongs to a different script in the same repository.
- File names mentioned in plain text or code. Only real links are followed.
- Formats other than Markdown, which it lists as not checked, and folders named `archive`, `internal` or `private`.
