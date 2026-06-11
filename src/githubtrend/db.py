from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import RepoCandidate
from .utils import ensure_dir


class TrendDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        ensure_dir(path.parent)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self.conn.close()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS repositories (
              repo TEXT PRIMARY KEY,
              payload TEXT NOT NULL,
              score REAL DEFAULT 0,
              fetched_at TEXT NOT NULL,
              drafted_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_repositories_score ON repositories(score DESC);
            """
        )
        self.conn.commit()

    def upsert_repo(self, repo: RepoCandidate) -> None:
        self.conn.execute(
            """
            INSERT INTO repositories(repo, payload, score, fetched_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(repo) DO UPDATE SET
              payload=excluded.payload,
              score=excluded.score,
              fetched_at=excluded.fetched_at
            """,
            (repo.repo, json.dumps(repo.to_dict(), ensure_ascii=False), repo.score, repo.fetched_at),
        )
        self.conn.commit()

    def mark_drafted(self, repo: str, drafted_at: str) -> None:
        self.conn.execute("UPDATE repositories SET drafted_at=? WHERE repo=?", (drafted_at, repo))
        self.conn.commit()

    def has_draft(self, repo: str) -> bool:
        row = self.conn.execute("SELECT drafted_at FROM repositories WHERE repo=?", (repo,)).fetchone()
        return bool(row and row["drafted_at"])

    def list_ranked(self, limit: int = 10, include_drafted: bool = False) -> list[RepoCandidate]:
        where = "" if include_drafted else "WHERE drafted_at IS NULL"
        rows = self.conn.execute(
            f"SELECT payload FROM repositories {where} ORDER BY score DESC, fetched_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [RepoCandidate.from_dict(json.loads(row["payload"])) for row in rows]

