"""Synthetic-data tests for the readme skill's check of docs against the repository."""

from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "skills" / "readme" / "scripts" / "check_docs.py"
sys.path[:0] = [str(SCRIPT.parent), str(Path(__file__).parent)]

import check_docs  # noqa: E402
import check_readme  # noqa: E402
from docs_cases import CASES, SCRIPT as SAMPLE  # noqa: E402

CODE = {
    "scripts/fit.R": 'option_list <- list(make_option("--year"), make_option("--out-dir"))\n',
    "scripts/tool.py": "import typer\n\ndef main(dry_run: bool = False, cache: bool = True): ...\n",
    "renv.lock": '{"Packages": {}}\n',
}


def run_all_checks(text: str, code: check_docs.Code) -> None:
    rows = check_readme.split_lines(text)
    check_readme.check_private_paths(rows)
    check_readme.check_headings(rows)
    check_readme.check_links(rows, Path("/x/README.md"), Path("/x"), {"a.py"})
    check_docs.check_options(rows, code)


def check(files: dict[str, str | bytes]) -> list[tuple[str, int, str]]:
    """Write files and the sample code into a new Git repository and return (file, line, kind)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = Path(tmpdir).resolve()
        for name, content in {**CODE, **files}.items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        subprocess.run(["git", "init", "-q", "--template=", str(repo)], check=True)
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

    def test_awkward_and_hostile_documents(self) -> None:
        self.assertEqual(len({name for name, _, _ in CASES}), len(CASES), "case names must differ")
        with ThreadPoolExecutor(4) as pool:  # each case has its own folder; Git is the slow part
            results = list(pool.map(lambda case: check({"scripts/a.py": SAMPLE, **case[1]}), CASES))
        for (name, _, expected), found in zip(CASES, results):
            with self.subTest(name):
                self.assertEqual(sorted(kind for _, _, kind in found), sorted(expected))

    def test_links_and_unreadable_files_are_named_and_never_followed(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            outside = Path(tmpdir, "secret.md")
            outside.write_text("/Users/someone/secret\n", encoding="utf-8")
            docs = Path(tmpdir, "repo", "docs")
            docs.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(docs.parent)], check=True)
            os.symlink(outside, docs / "file.md")
            os.symlink(outside.parent, docs / "folder")
            (docs / "locked.md").write_text("x", encoding="utf-8")
            (docs / "locked.md").chmod(0)
            found = check_docs.check_docs(docs.parent.resolve())
            (docs / "locked.md").chmod(0o600)
        names = ["docs/file.md", "docs/folder", "docs/locked.md"]
        self.assertEqual([(name, finding.kind) for name, finding in found], [(n, "not-checked") for n in names])

    def test_link_to_a_deleted_file_is_broken(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir).resolve()
            (repo / "old.md").write_text("x", encoding="utf-8")
            (repo / "README.md").write_text("[a](old.md)\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            self.assertEqual(check_docs.check_docs(repo), [])
            (repo / "old.md").unlink()
            self.assertEqual([finding.kind for _, finding in check_docs.check_docs(repo)], ["broken-link"])

    def test_random_text_never_stops_the_check(self) -> None:
        pieces = ["`", "``", "```\n", "~~~\n", "<!--", "-->", "[a]", "(", "<", ">", ")", "# T\n", "--", "--x", "\\\n", "\n\n"]
        pieces += ["| ", "&&", "a.py ", "python ", "-m ", "\0", "\ufeff", "/Users/a", "](", ' "', "===\n", "$(", "%zz", "../", "[^1]: "]
        code = check_docs.Code(Path("/x"), set())
        code.scripts = {"a.py"}
        chooser = random.Random(7)
        for _ in range(3000):
            text = "".join(chooser.choices(pieces, k=chooser.randint(1, 40)))
            with self.subTest(repr(text)):
                run_all_checks(text, code)

    def test_very_long_lines_do_not_stall_the_check(self) -> None:
        program = (
            "import sys; sys.path[:0] = sys.argv[1:3]\n"
            "import check_docs, test_check_docs\nfrom pathlib import Path\n"
            "code = check_docs.Code(Path('/x'), set()); code.scripts = {'a.py'}\n"
            "for unit in ['[', '](', '](a(', '<a ', '<!--', '` ', '``', '[x]:', 'a.py ', '--a ']:\n"
            "    test_check_docs.run_all_checks('python a.py ' + unit * 20000, code)\n"
            "test_check_docs.run_all_checks('# a' + ' ' * 50000 + 'b', code)\n"
        )
        folders = [str(SCRIPT.parent), str(Path(__file__).parent)]
        subprocess.run([sys.executable, "-B", "-c", program, *folders], check=True, timeout=30)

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
