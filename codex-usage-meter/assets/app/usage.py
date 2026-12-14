"""Read Codex usage locally, without retaining chat messages or writing to Codex."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path


SHANGHAI = timezone(timedelta(hours=8))
UNKNOWN = "未标明"


@dataclass(frozen=True, slots=True)
class Entry:
    ts: datetime
    sid: str
    title: str
    model: str
    turn: str
    input: int
    cached: int
    output: int
    total: int
    summary: bool = False


def _title(text):
    if not isinstance(text, str):
        return ""
    text = " ".join(text.split())
    return text if len(text) <= 36 else text[:35] + "…"


def _when(value):
    if isinstance(value, (int, float)):
        dt = datetime.fromtimestamp(value, SHANGHAI)
    else:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is not None:
            dt = dt.astimezone(SHANGHAI)
    return dt.replace(tzinfo=None)


def _numbers(usage):
    if not isinstance(usage, dict):
        return None
    inp = int(usage.get("input_tokens") or 0)
    cached = int(usage.get("cached_input_tokens") or 0)
    out = int(usage.get("output_tokens") or 0)
    total = int(usage.get("total_tokens", inp + out))
    if min(inp, cached, out, total) < 0:
        raise ValueError("Negative usage")
    return (inp, min(inp, cached), out, total)


@dataclass
class _Rollout:
    offset: int = 0
    stamp: tuple = ()
    sid: str = ""
    parent: str = ""
    agent: str = ""
    turn: str = ""
    model: str = ""
    turns: set = field(default_factory=set)
    samples: list = field(default_factory=list)
    invalid: int = 0

    def consume(self, row):
        kind = row.get("type")
        data = row.get("payload") or {}
        if kind == "session_meta" and not self.sid:
            # Forks can contain a second, copied parent session_meta.
            self.sid = data.get("id") or data.get("session_id") or ""
            self.parent = data.get("forked_from_id") or data.get("parent_thread_id") or ""
            self.agent = _title(data.get("agent_path"))
            self.model = data.get("model") or ""
        if kind == "turn_context" or (kind == "event_msg" and data.get("type") == "task_started"):
            self.turn = data.get("turn_id") or self.turn
            if self.turn:
                self.turns.add(self.turn)
            self.model = data.get("model") or self.model
        if kind != "event_msg" or data.get("type") != "token_count":
            return
        info = data.get("info") or {}
        total = _numbers(info.get("total_token_usage"))
        last = _numbers(info.get("last_token_usage"))
        if total or last:
            ts = _when(row["timestamp"])
            turn = data.get("turn_id") or self.turn
            if turn:
                self.turns.add(turn)
            self.samples.append((ts, turn, info.get("model") or self.model, total, last))

    def update(self, path, stamp):
        with path.open("rb") as stream:
            stream.seek(self.offset)
            while raw := stream.readline():
                if not raw.endswith(b"\n"):
                    break  # Writer is still appending this line.
                self.offset += len(raw)
                if not any(key in raw for key in (
                    b'"session_meta"', b'"turn_context"', b'"task_started"', b'"token_count"'
                )):
                    continue
                try:
                    self.consume(json.loads(raw))
                except (ValueError, KeyError, AttributeError, TypeError, OverflowError, OSError):
                    self.invalid += 1
        self.stamp = stamp

    def entries(self, sid, title, inherited):
        previous = (0, 0, 0, 0)
        last_event = None
        copied = False
        for sample in self.samples:
            ts, turn, model, total, last = sample
            if sample == last_event:
                continue
            last_event = sample
            if turn and turn in inherited:
                # A fork may restart at zero, or carry its parent's counter.
                previous = total or previous
                copied = True
                continue
            if copied and total and last == total:
                previous = (0, 0, 0, 0)
            copied = False
            if total:
                if total[3] == previous[3]:
                    continue
                if total[3] < previous[3]:
                    if not last or total[3] != last[3]:
                        continue  # Out-of-order snapshot, not a fresh counter.
                    previous = (0, 0, 0, 0)
                counts = tuple(now - old for now, old in zip(total, previous))
                previous = total
            else:
                counts = last
                previous = tuple(old + inc for old, inc in zip(previous, counts))
            if counts[3] <= 0:
                continue
            # A resumed thread can begin with a cumulative count much higher
            # than the actual request. Never charge its past to the new day.
            if last and 0 < last[3] < counts[3]:
                yield Entry(ts, sid, title, UNKNOWN, "", 0, 0, 0, counts[3] - last[3], True)
                counts = last
            inp, cached, out, amount = counts
            if min(inp, cached, out) < 0 or not (inp or out):
                yield Entry(ts, sid, title, UNKNOWN, "", 0, 0, 0, amount, True)
            else:
                yield Entry(ts, sid, title, model or UNKNOWN, turn, inp, min(cached, inp), out, amount)


class Collector:
    """Use one instance on a single worker to incrementally scan local rollouts."""

    def __init__(self, root: Path | None = None):
        self.root = Path(root or os.environ.get("CODEX_HOME") or Path.home() / ".codex").absolute()
        self.errors: list[str] = []
        self._files: dict[Path, _Rollout] = {}
        self._threads = {}

    def _index(self):
        names = {}
        path = self.root / "session_index.jsonl"
        if path.is_file():
            try:
                with path.open("rb") as source:
                    for line in source:
                        try:
                            data = json.loads(line)
                            name = _title(data.get("thread_name"))
                            if name:
                                names[data["id"]] = name
                        except (ValueError, KeyError, TypeError, AttributeError):
                            continue
            except OSError:
                self.errors.append("无法读取会话名称")
        return names

    def _database(self):
        candidates = [p for p in self.root.glob("state_*.sqlite") if p.stem[6:].isdigit()]
        if not candidates:
            return {}
        path = max(candidates, key=lambda p: int(p.stem[6:]))
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.4)) as db:
                columns = {row[1] for row in db.execute("PRAGMA table_info(threads)")}
                wanted = ["id", "tokens_used", "updated_at", "name", "agent_path", "rollout_path"]
                selected = [key if key in columns else "NULL" for key in wanted]
                # Older Codex versions use the first prompt as title. Do not
                # copy that field to the desktop when no display name exists.
                if {"title", "first_user_message"} <= columns:
                    selected.append("CASE WHEN title IS NOT first_user_message THEN title END")
                else:
                    selected.append("title" if "title" in columns else "NULL")
                query = "SELECT " + ",".join(selected) + " FROM threads"
                self._threads = {row[0]: dict(zip(wanted + ["title"], row)) for row in db.execute(query)}
        except (sqlite3.Error, OSError):
            self.errors.append("暂时无法读取 Codex 历史汇总")
        return self._threads

    def _read(self, path):
        stat = path.stat()
        stamp = (stat.st_ino, stat.st_size, stat.st_mtime_ns)
        state = self._files.get(path)
        if state and stamp == state.stamp:
            return state
        if not state or not state.stamp or stamp[0] != state.stamp[0] or stamp[1] <= state.stamp[1]:
            state = _Rollout()
        state.update(path, stamp)
        self._files[path] = state
        return state

    def scan(self) -> list[Entry]:
        self.errors = []
        if not self.root.is_dir():
            self.errors.append("找不到本机 Codex 数据目录")
            return []
        db = self._database()
        names = self._index()
        paths = {p for sub in ("sessions", "archived_sessions")
                 for p in (self.root / sub).rglob("*.jsonl")}
        for row in db.values():
            if row["rollout_path"]:
                path = Path(str(row["rollout_path"]).removeprefix("\\\\?\\"))
                if (path not in paths and path.suffix == ".jsonl"
                        and path.is_relative_to(self.root) and path.is_file()):
                    paths.add(path)
        self._files = {p: state for p, state in self._files.items() if p in paths}
        logs = {}
        for path in sorted(paths):
            try:
                log = self._read(path)
            except OSError:
                self.errors.append("部分会话日志正在被占用")
                continue
            if log.invalid:
                self.errors.append(f"已跳过 {log.invalid} 条无效记录")
            sid = log.sid
            if not sid:
                match = re.search(r"[0-9a-fA-F-]{36}$", path.stem)
                sid = match.group() if match else path.stem
            # During archival a second copy of the same rollout can be visible.
            if sid not in logs or len(log.samples) > len(logs[sid].samples):
                logs[sid] = log
        result = []
        for sid in sorted(set(db) | set(logs)):
            log = logs.get(sid)
            meta = db.get(sid, {})
            agent = _title(meta.get("agent_path")) or (log.agent if log else "")
            title = names.get(sid) or _title(meta.get("name")) or _title(meta.get("title"))
            title = title or ("子任务 · " + agent.rsplit("/", 1)[-1] if agent else "会话 " + sid[:8])
            counted = 0
            if log:
                parent = logs.get(log.parent)
                for item in log.entries(sid, title, parent.turns if parent else ()):
                    result.append(item)
                    counted += item.total
            remaining = (meta.get("tokens_used") or 0) - counted
            if remaining > 0:
                ts = _when(meta.get("updated_at") or 0)
                result.append(Entry(ts, sid, title, UNKNOWN, "", 0, 0, 0, remaining, True))
        result.sort(key=lambda item: item.ts)
        return result
