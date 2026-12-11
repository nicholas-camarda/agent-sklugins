# agent-sklugins

Personally authored agent skills for Codex and Claude Code: research-analysis review, documentation audits, workspace governance, paper reading, and session handoffs. Each skill is a folder with a `SKILL.md`, so any agent that reads that layout can use it. For example, `$research-partner` (Codex) or `/research-partner` (Claude Code) reviews an analysis repository for statistical, implementation and interpretation problems.

## Skills

| Skill | Use it to |
| --- | --- |
| `research-partner` | Run a data-first, multi-lane review of an analysis repository (`scripts/research_partner.py run`). |
| `assess-literature-support`, `design-robustness-tests`, `inspect-analysis-artifacts`, `review-documentation-consistency`, `review-implementation-validity`, `review-scientific-interpretation`, `review-statistical-validity`, `synthesize-review` | Run one research-partner review lane on its own. |
| `documentation-wizard` | Check README and `docs/` claims against live CLI flags, schemas and paths (`scripts/documentation_wizard.py`). |
| `workspace-governor` | Audit workspace layout and publish readiness; preview and verify moves (`scripts/workspace_governor.py`). |
| `readme` | Write or audit a repository README against a fixed section order and wording rules; check links, private paths and length (`scripts/check_readme.py`). |
| `research-agents` | Create or audit `AGENTS.md` files for research repositories. |
| `journal-club` | Walk through shared papers figure by figure and table by table. |
| `handoff` | Write a self-contained brief for another agent or session. |
| `manuscript-revision` | Answer reviewers with the smallest set of correct changes, from a frozen submitted state. |
| `diagnostics-workbook` | Build and check the per-goal `diagnostics.xlsx` workbooks and `Record_Issues` sheets. |

## Requirements

- Python 3.10 or later for the helper scripts (standard library only).
- `coverage` only when generating coverage reports.

## Install

```bash
git clone https://github.com/nicholas-camarda/agent-sklugins.git
cd agent-sklugins
python scripts/install_skills.py install
```

This validates every skill, then symlinks each `skills/<name>/` into `~/.agents/skills/` (read by Codex) and `~/.claude/skills/` (read by Claude Code). Edits in the repository take effect immediately. Restart the agent to pick up new skills.

An existing real directory is replaced only if it is identical to the repository copy; otherwise the installer stops before changing anything. It refuses to run from a `.claude/worktrees/` checkout, so links never point at a temporary folder. Use `--skill <name>` to link a subset and `--dry-run` to preview.

## Adding a skill

Create `skills/<name>/SKILL.md` with `name:` equal to the folder name and a `description:` that starts with "Use when". Put helper code in `skills/<name>/scripts/` and long reference text in `skills/<name>/references/`. A helper script named `<name_with_underscores>.py` that accepts `validate` is run by the installer.

## Layout

```text
skills/<name>/SKILL.md      Skill instructions
skills/<name>/scripts/      Optional helper CLI
skills/<name>/references/   Optional detailed policy text
scripts/                    Installer and coverage generator
tests/                      Synthetic-data tests and fixtures
```

## Development

```bash
python -m unittest tests/test_skills.py
python -m unittest discover -s tests/skills/documentation-wizard -v
python -m unittest discover -s tests/skills/research-partner -v
python -m unittest discover -s tests/skills/workspace-governor -v
python -m unittest discover -s tests/skills/readme -v
python scripts/generate_skill_coverage.py   # writes runtime/skill-coverage/<skill>/coverage.xml
```

Tests use only synthetic fixtures under `tests/fixtures/`. Planning history from earlier work is kept under `docs/superpowers/`.

## License

See [LICENSE](LICENSE).
