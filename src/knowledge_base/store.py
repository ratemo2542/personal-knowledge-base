"""SQLite storage and full-text retrieval."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class KnowledgeStore:
    """Store notes locally and search them with SQLite FTS5."""

    def __init__(self, database: str | Path = "knowledge.db") -> None:
        self.database = str(database)
        Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts
                USING fts5(title, content, content='notes', content_rowid='id')
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
                    INSERT INTO notes_fts(rowid, title, content)
                    VALUES (new.id, new.title, new.content);
                END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
                    INSERT INTO notes_fts(notes_fts, rowid, title, content)
                    VALUES ('delete', old.id, old.title, old.content);
                END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
                    INSERT INTO notes_fts(notes_fts, rowid, title, content)
                    VALUES ('delete', old.id, old.title, old.content);
                    INSERT INTO notes_fts(rowid, title, content)
                    VALUES (new.id, new.title, new.content);
                END
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS note_tags (
                    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
                    PRIMARY KEY (note_id, tag_id)
                )
            """)

    def add(
        self, title: str, content: str, source: str | None = None, tags: list[str] | None = None
    ) -> int:
        title, content = title.strip(), content.strip()
        if not title or not content:
            raise ValueError("Title and content must not be empty.")
        if len(title) > 300 or len(content) > 1_000_000:
            raise ValueError("Title or content exceeds the allowed size.")
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO notes(title, content, source) VALUES (?, ?, ?)",
                (title, content, source),
            )
            note_id = int(cursor.lastrowid)
            for tag in sorted({item.strip().lower() for item in (tags or []) if item.strip()}):
                db.execute("INSERT OR IGNORE INTO tags(name) VALUES (?)", (tag,))
                tag_id = db.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()["id"]
                db.execute(
                    "INSERT INTO note_tags(note_id, tag_id) VALUES (?, ?)", (note_id, tag_id)
                )
            return note_id

    def get(self, note_id: int) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
            if row is None:
                return None
            result = dict(row)
            result["tags"] = [
                r["name"]
                for r in db.execute(
                    "SELECT t.name FROM tags t JOIN note_tags nt ON nt.tag_id=t.id "
                    "WHERE nt.note_id=? ORDER BY t.name",
                    (note_id,),
                )
            ]
            return result

    def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        if not query.strip():
            raise ValueError("Search query must not be empty.")
        if not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100.")
        with self._connect() as db:
            rows = db.execute(
                "SELECT n.id, n.title, snippet(notes_fts, 1, '[', ']', '…', 16) AS excerpt, "
                "n.source, n.updated_at FROM notes_fts "
                "JOIN notes n ON n.id=notes_fts.rowid "
                "WHERE notes_fts MATCH ? ORDER BY rank LIMIT ?",
                (query, limit),
            ).fetchall()
            return [dict(row) for row in rows]

    def list_notes(self, limit: int = 50) -> list[dict[str, Any]]:
        if not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100.")
        with self._connect() as db:
            return [
                dict(row)
                for row in db.execute(
                    "SELECT id, title, source, updated_at FROM notes "
                    "ORDER BY updated_at DESC LIMIT ?",
                    (limit,),
                )
            ]

    def delete(self, note_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            return cursor.rowcount > 0

    def all_notes(self) -> list[dict[str, Any]]:
        """Return every note with tags for a complete backup."""
        with self._connect() as db:
            ids = [row["id"] for row in db.execute("SELECT id FROM notes ORDER BY id")]
        return [self.get(note_id) for note_id in ids]
