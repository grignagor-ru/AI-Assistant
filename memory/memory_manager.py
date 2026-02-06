from __future__ import annotations

import json
import sqlite3
import time
from collections import deque
from pathlib import Path
from typing import Any


class MemoryManager:
    def __init__(self, db_path: str = "data/memory.sqlite3", json_path: str = "data/memory.json", short_term_size: int = 30):
        self.short_term = deque(maxlen=short_term_size)
        self.db_path = Path(db_path)
        self.json_path = Path(json_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self._init_db()

    def _init_db(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def add_event(self, kind: str, payload: dict[str, Any]) -> None:
        event = {"ts": time.time(), "kind": kind, "payload": payload}
        self.short_term.append(event)
        self.conn.execute(
            "INSERT INTO memory_events(ts, kind, payload) VALUES (?, ?, ?)",
            (event["ts"], kind, json.dumps(payload, ensure_ascii=False)),
        )
        self.conn.commit()
        self._sync_json()

    def recent_context(self, n: int = 8) -> list[dict[str, Any]]:
        return list(self.short_term)[-n:]

    def search_long_term(self, keyword: str, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT ts, kind, payload FROM memory_events WHERE payload LIKE ? ORDER BY ts DESC LIMIT ?",
            (f"%{keyword}%", limit),
        ).fetchall()
        return [
            {"ts": ts, "kind": kind, "payload": json.loads(payload)}
            for ts, kind, payload in rows
        ]

    def auto_summarize(self, llm=None, batch_size: int = 20) -> str:
        rows = self.conn.execute(
            "SELECT kind, payload FROM memory_events ORDER BY ts DESC LIMIT ?", (batch_size,)
        ).fetchall()
        raw_items = [f"{kind}: {payload}" for kind, payload in rows]
        if not raw_items:
            return ""

        if llm is None:
            summary = " | ".join(raw_items[:5])
        else:
            prompt = (
                "Суммаризируй последние события Android-агента. Верни короткий технический summary.\n"
                + "\n".join(raw_items)
            )
            summary = llm.complete(prompt)["text"].strip()

        self.add_event("summary", {"text": summary})
        return summary

    def _sync_json(self) -> None:
        rows = self.conn.execute("SELECT ts, kind, payload FROM memory_events ORDER BY ts DESC LIMIT 200").fetchall()
        data = [
            {"ts": ts, "kind": kind, "payload": json.loads(payload)}
            for ts, kind, payload in rows
        ]
        self.json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
