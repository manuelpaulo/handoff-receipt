"""Offline tests for handoff-receipt."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hooks"))
import handoff_receipt as hr  # noqa: E402


def line(kind, content, cwd="/repo", branch="main"):
    return json.dumps({"type": kind, "cwd": cwd, "gitBranch": branch, "message": {"content": content}}) + "\n"


def use(i, name, **inp):
    return {"type": "tool_use", "id": i, "name": name, "input": inp}


def res(i, text, err=False):
    return {"type": "tool_result", "tool_use_id": i, "content": text, "is_error": err}


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.t = os.path.join(self.d, "agent.jsonl")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)
        os.environ.pop("HANDOFF_RECEIPT_DISABLE", None)

    def transcript(self, *lines):
        with open(self.t, "w") as f:
            f.writelines(lines)

    def ev(self, report, **kw):
        e = {"hook_event_name": "SubagentStop", "agent_transcript_path": self.t, "cwd": self.d,
             "agent_id": "a1", "last_assistant_message": report}
        e.update(kw)
        return hr.handle(e)

    def test_record(self):
        self.transcript(
            line("assistant", [use("1", "Bash", command="pytest -q")]),
            line("user", [res("1", "3 passed")]),
            line("assistant", [use("2", "Edit", file_path="/repo/a.py")]),
            line("user", [res("2", "ok")]),
            line("assistant", [use("3", "Bash", command="rm -rf build")]),
            line("user", [res("3", "Permission to use Bash has been denied.")]),
            line("assistant", [use("4", "Bash", command="false")]),
            line("user", [res("4", "exit 1", err=True)]),
            line("assistant", [use("5", "Bash", command="pytest && echo")]),
            line("user", [res("5", "This command requires approval", err=True)]),
        )
        r = hr.read_record(self.t)
        self.assertEqual(r["cwd"], "/repo")
        self.assertEqual([c["status"] for c in r["commands"]], ["ok", "denied", "error", "not run (needed approval)"])
        self.assertEqual(r["files"], ["/repo/a.py"])
        self.assertEqual(r["denied"], ["Bash", "Bash"])

    def test_blocks_once_with_receipt(self):
        self.transcript(line("assistant", [use("1", "Bash", command="pytest")]), line("user", [res("1", "ok")]))
        out = self.ev("All tests pass.")
        self.assertEqual(out["decision"], "block")
        self.assertIn(hr.MARK, out["reason"])
        self.assertIn("`pytest` → ok", out["reason"])
        self.assertNotIn("⚠", out["reason"])
        self.assertIsNone(self.ev("All tests pass.\n\n**%s**\n..." % hr.MARK))
        self.assertIsNone(self.ev("All tests pass.", stop_hook_active=True))
        self.assertTrue(os.path.exists(os.path.join(self.d, hr.STATE_DIR, "a1.json")))

    def test_flags_predictions(self):
        self.transcript(line("assistant", [use("1", "Read", file_path="/repo/t.py")]), line("user", [res("1", "...")]))
        out = self.ev("The tests pass: test_total returns 8.")
        self.assertIn("predictions, not executions", out["reason"])
        self.assertIn("Commands: none", out["reason"])

    def test_disable_and_missing(self):
        self.transcript(line("assistant", []))
        os.environ["HANDOFF_RECEIPT_DISABLE"] = "1"
        self.assertIsNone(self.ev("x"))
        os.environ.pop("HANDOFF_RECEIPT_DISABLE")
        self.assertIsNone(hr.handle({"hook_event_name": "SubagentStop", "agent_transcript_path": "/nope"}))


if __name__ == "__main__":
    unittest.main()
