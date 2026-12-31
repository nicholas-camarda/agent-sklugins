"""Synthetic-data tests for the readme skill's check of docs against the repository."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "skills" / "readme" / "scripts" / "check_docs.py"
sys.path.insert(0, str(SCRIPT.parent))

import check_docs  # noqa: E402

CODE = {
    "scripts/fit.R": 'option_list <- list(make_option("--year"), make_option("--out-dir"))\n',
    "scripts/tool.py": "import typer\n\ndef main(dry_run: bool = False, cache: bool = True): ...\n",
    "renv.lock": '{"Packages": {}}\n',
}


def check(files: dict[str, str | bytes]) -> list[tuple[str, int, str]]:
    """Write files and the sample code into a new Git repository and return (file, line, kind)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = Path(tmpdir).resolve()
        for name, content in {**CODE, **files}.items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        before = {path: path.read_bytes() for path in repo.rglob("*") if path.is_file()}
        found = [(name, finding.line, finding.kind) for name, finding in check_docs.check_docs(repo)]
        assert before == {path: path.read_bytes() for path in repo.rglob("*") if path.is_file()}
        return found


class CheckDocsTests(unittest.TestCase):
    def test_options_the_code_defines_are_not_reported(self) -> None:
        text = (
            "Run `Rscript scripts/fit.R --year 2020 --out-dir=x --help`.\n\n"
            "```bash\npython scripts/tool.py --dry-run --no-cache | sort --reverse\n"
            "python scripts/tool.py && git log --oneline\npip install --upgrade widget\npython ez_setup.py --wheel\n```\n"
        )
        self.assertEqual(check({"docs/use.md": text}), [])

    def test_removed_option_is_reported_in_prose_and_commands(self) -> None:
        text = "Run `Rscript scripts/fit.R --years 2020`.\n\n```sh\npython scripts/tool.py --old-flag\n```\n"
        self.assertEqual(check({"README.md": text}), [("README.md", 1, "unknown-option"), ("README.md", 4, "unknown-option")])

    def test_outputs_and_lockfiles_are_not_reported(self) -> None:
        self.assertEqual(check({"docs/methods.md": "Results go to `a_rates.tsv` and `run/info.json`.\n"}), [])

    def test_links_and_private_paths_are_checked_from_each_file(self) -> None:
        files = {
            "README.md": "# Widget\n\n[Use](docs/use.md#run)\n",
            "docs/use.md": "# Use\n\n## Run\n\n[home](../README.md) [bad](docs/use.md) [no](#none)\n\n"
            "`cd ~/Workspaces/widget`\n\n    /Users/someone/data\n\n/path/to/data and /Users/you/data\n",
        }
        expected = [("docs/use.md", 5, "broken-anchor"), ("docs/use.md", 5, "broken-link")]
        expected += [("docs/use.md", 7, "private-path"), ("docs/use.md", 9, "private-path")]
        self.assertEqual(check(files), expected)

    def test_private_and_ignored_docs_are_skipped_and_unreadable_ones_are_named(self) -> None:
        bad = "/Users/someone/data\n"
        skipped = ["docs/archive/a.md", "docs/.draft/a.md", "docs/a.local.md", "docs/ignored.md", "AGENTS.md"]
        files: dict[str, str | bytes] = {name: bad for name in skipped}
        files |= {".gitignore": "docs/ignored.md\n", "docs/b.rst": bad, "docs/wide.md": bad.encode("utf-16")}
        self.assertEqual(check(files), [("docs/b.rst", 1, "not-checked"), ("docs/wide.md", 1, "not-checked")])

    def test_command_line_exit_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            def run() -> int:
                return subprocess.run([sys.executable, str(SCRIPT), tmpdir], capture_output=True).returncode

            self.assertEqual(run(), 2)  # not a Git repository, so nothing was checked
            subprocess.run(["git", "init", "-q", tmpdir], check=True)
            readme = Path(tmpdir) / "README.md"
            readme.write_text("# Widget\n", encoding="utf-8")
            self.assertEqual(run(), 0)
            readme.write_text("[a](missing.md)\n", encoding="utf-8")
            self.assertEqual(run(), 1)


if __name__ == "__main__":
    unittest.main()
