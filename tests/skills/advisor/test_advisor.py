"""Read and message a director through an invented Orca that records what it was asked to do."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "skills/advisor/scripts"
FAKE = '''#!{python}
import json, sys
from pathlib import Path
home = Path(__file__).parent
state = json.loads((home / "state.json").read_text())
args = [a for a in sys.argv[1:] if a != "--json"]
with (home / "calls.jsonl").open("a") as log:
    log.write(json.dumps(args) + "\\n")
if state.get("broken") in (args[1], "all"):
    sys.exit("orca is not running")
def answer(result):
    print(json.dumps(dict(ok=True, result=result)))
if args[:2] == ["agent", "list"]:
    answer(dict(agents=state["chats"], truncated=state.get("truncated", False)))
elif args[:2] == ["agent", "read"]:
    chat = args[2].partition(":")[2]
    answer(dict(entries=state["said"].get(chat, []), limited=chat in state.get("cut", [])))
elif args[:2] == ["orchestration", "worker-list"]:
    answer(dict(workers=[dict(resource=dict(endpointIncarnation="structured:" + w)) for w in state["workers"]]
                + [dict(resource=None)]))
elif args[:2] == ["agent", "send"]:
    said = state["said"][args[2].partition(":")[2]]
    text = next(a for a in args if a.startswith("--text="))[7:]
    said += [dict(role="assistant", text=t) for t in state.get("late", [])]
    if not state.get("unseen"):
        said += [dict(role="user", text=text)]
    said += [dict(role="assistant", text=t) for t in state.get("reply", [])]
    (home / "state.json").write_text(json.dumps(state))
    answer(dict(status="accepted", receipt=dict(requestId="req-1")))
elif args[:2] == ["agent", "wait"]:
    status = state.get("wait", "done")
    result = dict(status=status, **(dict(outcome=state.get("outcome", "success")) if status == "done" else {}))
    print(json.dumps(dict(ok=True, result=result)))
    sys.exit({"done": 0, "timed_out": 2}.get(status, 1))
elif args[:2] == ["agent", "launch"]:
    answer(dict(outcome=dict(sessionId="new-1")))
'''


def user(text):
    return dict(kind="message", role="user", text=text)


def agent(text):
    return dict(kind="message", role="assistant", text=text)


class Advisor(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.repo = self.home / "tides"
        self.repo.mkdir()
        subprocess.run(["git", "-C", str(self.repo), "init", "-q"], check=True)
        self.orca = self.home / "orca"
        self.orca.write_text(FAKE.replace("{python}", sys.executable))
        self.orca.chmod(0o755)
        self.state = dict(chats=[], said={}, workers=[])
        self.message = self.home / "message.txt"
        self.message.write_text("$execute Don't stop. Use `make ship` & cost $5\n\nThen \"rest\".\n")

    def chat(self, name, *said, workspace="Director", state="done", at=1000, folder=None, worker=False, title=None):
        self.state["chats"].append(dict(
            orcaSessionId=name, kind="chat", agent="codex", state=state, workspace=workspace, title=title or f"title {name}",
            worktreeId=f"repo::{folder or self.repo}", updatedAt=str(at), lastAssistantMessage=None))
        self.state["said"][name] = list(said)
        if worker:
            self.state["workers"].append(name)

    def script(self, name, *args, me="advisor"):
        (self.home / "state.json").write_text(json.dumps(self.state))
        env = dict(os.environ, ORCA_CLI_COMMAND=str(self.orca), ORCA_AGENT_SESSION_ID=me)
        return subprocess.run([sys.executable, str(SCRIPTS / name), "--project", str(self.repo), *args],
                              env=env, text=True, capture_output=True)

    def tell(self, *args):
        return self.script("tell.py", "--file", str(self.message), *args)

    def calls(self, verb):
        log = self.home / "calls.jsonl"
        lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        return [line for line in lines if line[1] == verb]

    def test_a_reviewer_working_in_the_directors_workspace_is_not_the_director(self):
        self.chat("boss", user("$execute Ship build 8"), agent("Builder started."), at=1)
        self.chat("reviewer", agent("Reading the diff."), state="working", at=9, worker=True)
        shown = self.script("look.py")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("ID: boss", shown.stdout)
        self.assertIn("Ship build 8", shown.stdout)
        self.assertIn("Other chats at work: 1", shown.stdout)
        self.tell()
        self.assertEqual([call[2] for call in self.calls("send")], ["orca_session_id:boss"])

    def test_a_finished_reviewer_is_passed_over(self):
        self.chat("boss", user("Ship build 8"), agent("Working on it."), at=1)
        self.chat("old", user("You are a dispatched worker. Review it."), agent("No faults found."), at=8)
        self.assertIn("ID: boss", self.script("look.py").stdout)

    def test_a_newer_chat_beside_the_director_is_not_taken_for_it(self):
        signs = {
            "title": dict(said=[user("Ship build 8"), agent("On it.")], title="Director Chat"),
            "started as one": dict(said=[user("$director $execute Ship build 8"), agent("On it.")]),
            "workers report to it": dict(said=[user("Ship it"), user("From: w1 (worker_done) Subject: ok"), agent("Ok.")]),
        }
        for sign, chat in signs.items():
            with self.subTest(sign):
                self.setUp()
                self.chat("boss", *chat.pop("said"), at=1, **chat)
                self.chat("side", user("Make the director's tests faster"), agent("Looking."), state="working", at=9)
                self.assertIn("ID: boss", self.script("look.py").stdout)
                self.tell()
                self.assertEqual([call[2] for call in self.calls("send")], ["orca_session_id:boss"])

    def test_nothing_is_sent_when_two_chats_could_be_the_director(self):
        self.chat("one", user("Ship build 8"), agent("On it."), at=1)
        self.chat("two", user("Fix the Mac totals"), agent("On it."), at=9)
        shown = self.script("look.py")
        self.assertEqual(shown.returncode, 1)
        self.assertIn("unclear which chat", shown.stdout)
        self.assertEqual(self.tell().returncode, 1)
        self.assertEqual(self.calls("send"), [])
        self.assertEqual(self.tell("--chat", "one").returncode, 0)

    def test_nothing_is_sent_when_the_real_director_may_be_a_chat_that_shows_no_sign_of_it(self):
        def cleared_beside_an_older_director():
            self.chat("old", user("$director $execute Ship build 7"), agent("Shipped."), at=1)
            self.chat("boss", at=9, title="Director Chat")
        def cleared_and_untitled_beside_a_side_chat():
            self.chat("boss", at=1)
            self.chat("side", user("Fix the Mac totals"), agent("On it."), at=9)
        def long_running_beside_a_side_chat():
            self.chat("boss", agent("Build 8 is uploading."), at=1)
            self.state["cut"] = ["boss"]
            self.chat("side", user("Why did /director stall?"), agent("Looking."), at=9)
        def long_running_beside_a_side_chat_that_opens_with_the_command():
            self.chat("boss", agent("Build 8 is uploading."), at=1)
            self.state["cut"] = ["boss"]
            self.chat("side", user("/director why did it stall?"), agent("Looking."), at=9)
        for case in (cleared_beside_an_older_director, cleared_and_untitled_beside_a_side_chat,
                     long_running_beside_a_side_chat, long_running_beside_a_side_chat_that_opens_with_the_command):
            with self.subTest(case.__name__):
                self.setUp()
                case()
                self.assertIn("unclear which chat", self.script("look.py").stdout)
                self.assertEqual(self.tell().returncode, 1)
                self.assertEqual(self.tell("--start", "codex").returncode, 2)
                self.assertEqual(self.calls("send") + self.calls("launch"), [])
                self.assertEqual(self.tell("--chat", "boss").returncode, 0)

    def test_a_cleared_director_is_still_found_and_never_replaced_by_a_finished_reviewer(self):
        self.chat("boss", at=1, title="Director Chat")
        self.chat("old", user("You are a dispatched worker. Review it."), agent("No faults found."), at=8)
        shown = self.script("look.py").stdout
        self.assertIn("ID: boss", shown)
        self.assertIn("was cleared", shown)
        self.assertNotIn("No faults found", shown)
        self.assertEqual(self.tell("--start", "codex").returncode, 2)
        self.assertEqual(self.calls("launch"), [])

    def test_agent_mail_is_not_shown_as_the_users_order(self):
        self.chat("boss", user("Ship build 8"), agent("On it."), user("Done.\n[Agent mail. Status never wakes]"),
                  user("<skill>director</skill>"), agent("Builder is done."))
        self.assertIn("Last order from a person: Ship build 8", self.script("look.py").stdout)

    def test_the_advisors_own_chat_and_other_projects_are_never_used(self):
        self.chat("advisor", user("/advisor hi"), agent("Hello."), at=9)
        self.chat("elsewhere", user("Go"), agent("Going."), folder="/somewhere/else", at=8)
        self.assertEqual(self.script("look.py").returncode, 1)
        self.assertEqual(self.tell().returncode, 1)
        self.assertEqual(self.tell("--chat", "elsewhere").returncode, 2)
        self.assertEqual(self.script("look.py", "--read", "elsewhere").returncode, 2)
        self.assertEqual(self.calls("send"), [])

    def test_a_worker_cannot_be_messaged_even_when_named(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.chat("builder", agent("Compiling."), workspace="Release", state="working", worker=True)
        self.assertEqual(self.tell("--chat", "builder").returncode, 2)
        self.assertEqual(self.calls("send"), [])
        self.assertIn("Compiling.", self.script("look.py", "--read", "builder").stdout)

    def test_the_message_arrives_unchanged_and_only_the_new_reply_is_printed(self):
        self.chat("boss", user("Go"), agent("Old news."))
        self.state["reply"] = ["Understood. Stopping after the upload."]
        sent = self.tell()
        self.assertEqual(sent.returncode, 0, sent.stderr)
        self.assertEqual(self.calls("send")[0][3], "--text=" + self.message.read_text().strip())
        self.assertIn("Reply:\n- Understood", sent.stdout)
        self.assertNotIn("Old news", sent.stdout)

    def test_a_message_that_looks_like_an_option_is_still_sent_as_text(self):
        self.message.write_text("--now stop the release")
        self.assertEqual(self.tell("--start", "codex").returncode, 0)
        self.assertEqual(self.calls("launch")[0][-1], "--prompt=--now stop the release")
        self.chat("boss", user("Go"), agent("Going."))
        self.tell()
        self.assertEqual(self.calls("send")[0][3:], ["--text=--now stop the release"])

    def test_a_reply_is_only_what_was_said_after_the_message(self):
        self.chat("boss", user("Go"), agent("On it."))
        self.state.update(late=["Old turn: tests pass."], reply=["Stopped the builder.", "On it."])
        sent = self.tell().stdout
        self.assertIn("Reply:\n- Stopped the builder.\n- On it.", sent)
        self.assertNotIn("Old turn", sent)
        self.state.update(unseen=True, reply=[])
        sent = self.tell().stdout
        self.assertNotIn("Old turn", sent)
        self.assertNotIn("On it.", sent)

    def test_the_answer_to_an_earlier_identical_message_is_not_shown_again(self):
        self.message.write_text("Stop the upload.")
        self.chat("boss", user("Stop the upload."), agent("Done, stopped it."))
        self.state.update(wait="timed_out", unseen=True)
        self.assertNotIn("Done, stopped it.", self.tell("--wait", "1").stdout)
        self.state.update(wait="done", outcome="success")
        self.assertIn("Done, stopped it.", self.tell("--retry", "req-1").stdout)

    def test_what_became_of_the_message_is_told_truthfully(self):
        for status, code, words in (("refused", 2, "refused"), ("fenced", 2, "cleared or replaced"),
                                    ("unproven", 2, "cannot tell"), ("new-status", 2, "cannot tell"),
                                    ("shared", 0, "joined"), ("timed_out", 0, "not finished")):
            with self.subTest(status):
                self.setUp()
                self.chat("boss", user("Go"), agent("Going."))
                self.state.update(wait=status, reply=["Something."])
                sent = self.tell("--wait", "1")
                self.assertEqual(sent.returncode, code, sent.stderr)
                self.assertIn(words, sent.stdout + sent.stderr)
                self.assertNotIn("Reply:", sent.stdout)
                self.assertEqual("Something." in sent.stdout, code == 0)
        self.setUp()
        self.chat("boss", user("Go"), agent("Going."))
        self.state.update(outcome="failed", reply=["Half an answ"])
        sent = self.tell()
        self.assertIn("without a full answer (failed)", sent.stdout)
        self.assertNotIn("Reply:", sent.stdout)

    def test_a_busy_director_is_reported_as_not_having_answered(self):
        self.chat("boss", user("Go"), agent("Busy."), state="working")
        self.state["wait"] = "timed_out"
        sent = self.tell("--wait", "1")
        self.assertEqual(sent.returncode, 0, sent.stderr)
        self.assertIn("not finished", sent.stdout)
        self.assertNotIn("--now", self.calls("send")[0])
        self.tell("--now", "--retry", "req-1")
        self.assertEqual(self.calls("send")[1][4:], ["--now", "--retry-request", "req-1"])

    def test_an_order_that_keeps_unnamed_holds_is_not_sent(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.message.write_text("$execute Ship the export. All other holds stay.")
        for extra in ((), ("--start", "codex")):
            sent = self.tell(*extra)
            self.assertEqual(sent.returncode, 2)
            self.assertIn("without naming them", sent.stderr)
        self.assertEqual(self.calls("send") + self.calls("launch"), [])
        self.message.write_text("$execute Ship the export. Remove the “all other holds” line. No price changes.")
        self.assertEqual(self.tell().returncode, 0)

    def test_nothing_is_sent_when_the_message_is_empty_or_orca_cannot_be_read(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.message.write_text("  \n")
        self.assertEqual(self.tell().returncode, 2)
        self.message.write_text("Stop.")
        for broken in ("all", "list", "read", "worker-list"):
            self.state["broken"] = broken
            self.assertEqual(self.tell().returncode, 2, broken)
            self.assertEqual(self.script("look.py").returncode, 2, broken)
        self.state.update(broken=None, truncated=True)
        self.assertEqual(self.tell().returncode, 2)
        self.assertEqual(self.calls("send"), [])

    def test_a_failed_send_is_never_reported_as_sent(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.state["broken"] = "send"
        sent = self.tell()
        self.assertEqual((sent.returncode, sent.stdout), (2, ""))
        self.assertIn("Not confirmed", sent.stderr)

    def report(self, *args, me="boss"):
        return self.script("report.py", "--file", str(self.message), *args, me=me)

    def test_the_director_reaches_the_advisor_that_listens_and_is_marked_as_the_director(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.chat("advisor", user("/advisor hi"), agent("Hello."), workspace="Main")
        self.assertEqual(self.script("look.py", "--listen").returncode, 0)
        sent = self.report()
        self.assertEqual(sent.returncode, 0, sent.stderr)
        call = self.calls("send")[0]
        self.assertEqual(call[2], "orca_session_id:advisor")
        start = "--text=From the director, not the user:\nProject: tides\n\n" + self.message.read_text().strip() + "\n\n"
        self.assertTrue(call[3].startswith(start), call[3])
        self.assertIn("req-1", sent.stdout)
        self.report("--retry", "req-1")
        self.assertEqual(self.calls("send")[1][4:], ["--retry-request", "req-1"])

    def test_a_cleared_advisor_is_told_where_the_user_answers_and_to_pass_on_an_answer(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.chat("advisor", workspace="Main")
        self.script("look.py", "--listen")
        self.message.write_text("A question about signing is waiting. I will ask here.")
        self.assertEqual(self.report().returncode, 0)
        note = self.calls("send")[0][3].partition("I will ask here.")[2]
        for words in ("advisor skill", "in the director's chat, not in this one", "Do not ask it again", "give short background",
                      "send their answer to the director at once"):
            self.assertIn(words, note)

    def test_nothing_reaches_an_advisor_that_never_listened_or_has_closed(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.chat("advisor", user("/advisor hi"), agent("Hello."), workspace="Main")
        self.script("look.py")
        self.assertEqual(self.report().returncode, 1)
        self.script("look.py", "--listen")
        self.state["chats"].pop()
        self.assertEqual(self.report().returncode, 1)
        lost = self.report("--retry", "req-1")
        self.assertEqual(lost.returncode, 2)
        self.assertIn("may have arrived", lost.stderr)
        self.state["truncated"] = True
        self.assertEqual(self.report().returncode, 2)
        self.assertEqual(self.calls("send"), [])

    def test_the_director_can_still_be_read_when_this_chat_cannot_be_saved(self):
        self.chat("boss", user("Ship build 8"), agent("On it."))
        info = self.repo / ".git/info"
        (info / "advisor-chat").mkdir(parents=True)
        shown = self.script("look.py", "--listen")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("director cannot write to this chat", shown.stdout)
        self.assertIn("ID: boss", shown.stdout)

    def test_listening_works_in_a_repository_without_an_info_folder(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.chat("advisor", user("/advisor hi"), workspace="Main")
        shutil.rmtree(self.repo / ".git/info", ignore_errors=True)
        self.assertEqual(self.script("look.py", "--listen").returncode, 0)
        self.assertEqual(self.report().returncode, 0)

    def test_the_directors_news_is_not_shown_as_the_users_order(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.chat("advisor", user("Why is it slow?"), agent("Checking."), workspace="Main")
        self.script("look.py", "--listen")
        self.assertEqual(self.report().returncode, 0)
        self.state = json.loads((self.home / "state.json").read_text())
        shown = self.script("look.py", "--read", "advisor", me="other").stdout
        self.assertIn("Last order from a person: Why is it slow?", shown)

    def test_the_newest_listener_gets_the_news_and_every_checkout_shares_it(self):
        git = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)
        linked = self.home / "linked"
        subprocess.run([*git, "worktree", "add", "-q", str(linked)], check=True, capture_output=True)
        self.chat("first", user("/advisor hi"))
        self.chat("second", user("/advisor hi"))
        self.script("look.py", "--listen", me="first")
        self.script("look.py", "--project", str(linked), "--listen", me="second")
        self.assertEqual(self.report().returncode, 0)
        self.assertEqual(self.calls("send")[0][2], "orca_session_id:second")

    def test_the_advisor_cannot_write_to_itself_and_a_failed_report_is_not_called_sent(self):
        self.chat("advisor", user("/advisor hi"))
        self.script("look.py", "--listen")
        self.assertEqual(self.report(me="advisor").returncode, 2)
        self.message.write_text(" ")
        self.assertEqual(self.report().returncode, 2)
        self.message.write_text("Build 19 is ready.")
        self.state["broken"] = "send"
        failed = self.report()
        self.assertEqual((failed.returncode, failed.stdout), (2, ""))

    def test_a_director_is_started_once_and_never_beside_another(self):
        started = self.tell("--start", "codex")
        self.assertEqual(started.returncode, 0, started.stderr)
        launch = self.calls("launch")[0]
        self.assertEqual(launch[launch.index("--worktree") + 1], "name:Director")
        self.assertEqual(launch[-1], "--prompt=" + self.message.read_text().strip())
        self.chat("boss", user("Go"), agent("Going."))
        self.assertEqual(self.tell("--start", "codex").returncode, 2)
        self.assertEqual(len(self.calls("launch")), 1)

    def test_a_director_running_in_a_terminal_stops_a_second_one_from_starting(self):
        self.chat("boss", user("Go"), agent("Going."))
        self.state["chats"][0].update(kind="terminal", orcaSessionId=None)
        refused = self.tell("--start", "codex")
        self.assertEqual(refused.returncode, 2)
        self.assertIn("terminal", refused.stderr)
        self.assertEqual(self.calls("launch"), [])
        self.assertIn("terminal", self.script("look.py").stdout)


if __name__ == "__main__":
    unittest.main()
