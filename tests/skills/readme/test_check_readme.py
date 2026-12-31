"""Synthetic-data tests for the readme skill's checker."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "skills" / "readme" / "scripts" / "check_readme.py"

spec = importlib.util.spec_from_file_location("check_readme", SCRIPT)
check_readme = importlib.util.module_from_spec(spec)
import sys  # noqa: E402

sys.modules["check_readme"] = check_readme
spec.loader.exec_module(check_readme)

CLEAN = """# Widget

Widget counts things. For example, `widget count data.csv` prints one total per column.

![The summary screen](docs/screen.png)

## Requirements

- Python 3.12

## Install and first run

```bash
pip install -e .
widget count examples/data.csv
```

See [usage](#common-usage) and the [methods](docs/methods.md#totals).

## Common usage

| To | Do |
| --- | --- |
| Count a file | `widget count <file>` |

## License and contact

MIT. The home folder is `/path/to/data`.
"""

PROBLEMS = """# Widget

Widget is the canonical counter and currently supports CSV. It now supports TSV too.

## Quick Start

```bash
pip install -e .
widget count /Users/someone/data.csv
```

## Path Model

Outputs go to the Project Vault. See [methods](docs/missing.md), [tasks](TASKS.md) and [setup](#no-such-heading).

```bash
pip install -e .
```
"""


def kinds(text: str, max_lines: int = 120) -> list[str]:
    """Write a README into a synthetic repository and return the finding kinds."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = Path(tmpdir)
        (repo / "docs").mkdir()
        (repo / "docs" / "screen.png").write_bytes(b"")
        (repo / "docs" / "methods.md").write_text("# Methods\n\n## Totals\n\n```sh\n# Not a heading\n```\n", encoding="utf-8")
        readme = repo / "README.md"
        readme.write_text(text, encoding="utf-8")
        return [finding.kind for finding in check_readme.check_readme(readme, max_lines)]


class CheckReadmeTests(unittest.TestCase):
    def test_clean_readme_has_no_findings(self) -> None:
        self.assertEqual(kinds(CLEAN), [])

    def test_each_problem_is_reported_once_by_kind(self) -> None:
        found = kinds(PROBLEMS)
        expected = {
            "wording": 2,  # canonical, currently
            "history": 1,  # now supports
            "heading-case": 2,  # Quick Start, Path Model
            "private-path": 2,  # /Users/someone, Project Vault
            "broken-link": 2,  # docs/missing.md, TASKS.md
            "working-notes": 1,  # TASKS.md
            "broken-anchor": 1,
            "duplicate-command": 1,  # pip install -e .
        }
        self.assertEqual({kind: found.count(kind) for kind in set(found)}, expected)

    def test_anchors_for_repeated_headings_html_ids_and_linked_files(self) -> None:
        page = "# Widget\n\nIt counts.\n\n<a id=\"Top\"></a>\n\n## Setup\n\n## Setup\n\n"
        for target in ("#setup", "#setup-1", "#top", "docs/methods.md#totals", "docs/screen.png#x", "docs/methods.md"):
            self.assertEqual(kinds(f"{page}[a]({target})\n"), [], target)
        for target in ("#setup-2", "docs/methods.md#nope", "docs/methods.md#not-a-heading"):
            self.assertEqual(kinds(f"{page}[a]({target})\n"), ["broken-anchor"], target)

    def test_length_budget_and_missing_opening_are_reported(self) -> None:
        self.assertIn("length", kinds(CLEAN, max_lines=10))
        self.assertIn("structure", kinds("# Widget\n\n## Install\n\nRun it.\n"))
        self.assertIn("structure", kinds("Widget counts things.\n"))

    def test_headings_and_openings_at_the_edge_of_each_rule(self) -> None:
        self.assertEqual(kinds("# Widget Counter Tool\n\nIt counts.\n\n## Using JSON\n\n## Use C#\n"), [])
        self.assertEqual(kinds("## Install\n\nRun it.\n"), ["structure"])
        for opening in ("![Screen](docs/screen.png)", "[![Badge](https://example.org/b.svg)](docs/methods.md)", "```sh\nrun\n```"):
            self.assertEqual(kinds(f"# Widget\n\n{opening}\n\n## Install\n\nRun it.\n"), ["structure"], opening)

    def test_only_real_commands_count_as_repeated(self) -> None:
        for language, line in (("text", "a long line of output"), ("sh", "make test"), ("sh", "# a comment line here")):
            block = f"```{language}\n{line}\n```\n\n"
            self.assertEqual(kinds(f"# Widget\n\nIt counts.\n\n{block}{block}"), [], line)

    def test_code_and_placeholders_are_not_flagged_as_wording(self) -> None:
        text = "# Widget\n\nRun `widget --legacy`.\n\n```text\ncanonical currently /path/to/data\n```\n"
        self.assertEqual(kinds(text), [])

    def test_command_line_exit_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            with self.assertRaises(SystemExit) as stopped:
                check_readme.main([str(repo)])
            self.assertEqual(stopped.exception.code, 2)
            (repo / "README.md").write_text("# Widget\n\nWidget counts things.\n", encoding="utf-8")
            self.assertEqual(check_readme.main([str(repo)]), 0)
            (repo / "README.md").write_text(PROBLEMS, encoding="utf-8")
            self.assertEqual(check_readme.main([str(repo)]), 1)


if __name__ == "__main__":
    unittest.main()
