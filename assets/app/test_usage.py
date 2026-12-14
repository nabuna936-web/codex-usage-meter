import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

if __package__:
    from .usage import Collector
else:
    from usage import Collector


def row(kind, **payload):
    return {"type": kind, "payload": payload}


def sample(hour, cumulative, last=None):
    def usage(values):
        inp, cached, out = values
        return dict(input_tokens=inp, cached_input_tokens=cached, output_tokens=out,
                    total_tokens=inp + out, reasoning_output_tokens=out // 2)
    info = {"total_token_usage": usage(cumulative)}
    if last is not None:
        info["last_token_usage"] = usage(last)
    return {"timestamp": "2026-12-14T" + hour + "Z",
            "type": "event_msg", "payload": {"type": "token_count", "info": info}}


def append(path, *lines):
    with path.open("ab") as out:
        for line in lines:
            out.write(json.dumps(line).encode() + b"\n")


class UsageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "sessions" / "main.jsonl"
        self.log.parent.mkdir()
        self.collector = Collector(self.root)
        append(self.log, row("session_meta", id="main"),
               row("turn_context", model="one", turn_id="first"))

    def test_midnight_repeat_model_switch_and_partial_write(self):
        append(self.log, sample("15:59:59", (80, 20, 8)),
               sample("16:00:02", (80, 20, 8)),
               row("turn_context", model="two", turn_id="second"))
        data = json.dumps(sample("16:00:03", (147, 80, 11))).encode()
        with self.log.open("ab") as f:
            f.write(data[:40])
        self.assertEqual([e.total for e in self.collector.scan()], [88])
        with self.log.open("ab") as f:
            f.write(data[40:] + b"\n")
        result = self.collector.scan()
        self.assertEqual([(e.ts.day, e.model, e.turn, e.input, e.cached, e.output, e.total)
                          for e in result], [(14, "one", "first", 80, 20, 8, 88),
                                             (15, "two", "second", 67, 60, 3, 70)])
        self.assertEqual(result, self.collector.scan())
        self.assertFalse(self.collector.errors)

    def test_archive_and_child_do_not_replay_parent(self):
        append(self.log, sample("12:00:00", (180, 120, 9)))
        archive = self.root / "archived_sessions"
        archive.mkdir()
        (archive / "copy.jsonl").write_bytes(self.log.read_bytes())
        child = self.log.with_name("child.jsonl")
        append(child, row("session_meta", id="child", forked_from_id="main"),
               row("session_meta", id="main"),
               row("turn_context", model="one", turn_id="first"),
               sample("13:00:00", (180, 120, 9)),
               row("turn_context", model="two", turn_id="new"),
               sample("13:01:00", (44, 10, 7), (44, 10, 7)))
        self.assertEqual([(e.sid, e.total) for e in self.collector.scan()],
                         [("main", 189), ("child", 51)])
        sibling = self.log.with_name("sibling.jsonl")
        append(sibling, row("session_meta", id="sibling", parent_thread_id="main"),
               row("turn_context", model="one", turn_id="first"),
               sample("13:00:00", (180, 120, 9)),
               row("turn_context", model="two", turn_id="other"),
               sample("13:02:00", (350, 130, 18), (350, 130, 18)))
        self.assertEqual(sum(e.total for e in self.collector.scan()), 189 + 51 + 368)

    def test_missing_rollouts_fall_back_to_summary_without_charging_today(self):
        db = sqlite3.connect(self.root / "state_5.sqlite")
        try:
            db.execute("CREATE TABLE threads (id, updated_at, title, first_user_message, tokens_used)")
            db.executemany("INSERT INTO threads VALUES(?,?,?,?,?)",
                           [("past", 1700000000, "private", "private", 900),
                            ("main", 1797260000, "db", "body", 990)])
            db.commit()
        finally:
            db.close()
        append(self.root / "session_index.jsonl", {"id": "main", "thread_name": "short"})
        append(self.log, sample("16:00:00", (810, 100, 90), (100, 20, 5)))
        entries = self.collector.scan()
        self.assertEqual(sum(e.total for e in entries), 1890)
        self.assertEqual(sum(e.total for e in entries if not e.summary), 105)
        self.assertTrue(all(not (e.input or e.output or e.cached) for e in entries if e.summary))
        self.assertNotIn("private", {e.title for e in entries})
        self.assertEqual({e.title for e in entries if e.sid == "main"}, {"short"})
        append(self.log, sample("16:01:00", (890, 145, 100), (80, 45, 10)))
        newer = self.collector.scan()
        self.assertEqual(sum(e.total for e in newer), 1890)
        self.assertEqual(sum(e.total for e in newer if not e.summary), 195)


if __name__ == "__main__":
    unittest.main()
