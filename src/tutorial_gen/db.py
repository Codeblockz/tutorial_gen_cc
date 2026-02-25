"""SQLite database for tracking processed features and sync state."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from tutorial_gen.state import Feature

DEFAULT_DB_PATH = Path("tutorials") / "tutorial_gen.db"


class TutorialDB:
    """Tracks which features have been processed to avoid duplicates."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None

    # -- connection management ------------------------------------------------

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
            self.init_db()
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    # -- schema ---------------------------------------------------------------

    def init_db(self) -> None:
        """Create tables if they don't exist."""
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS processed_features (
                feature_id   TEXT PRIMARY KEY,
                title        TEXT NOT NULL,
                release_version TEXT NOT NULL,
                release_date TEXT NOT NULL,
                tutorial_path TEXT NOT NULL,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS sync_state (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    # -- sync state -----------------------------------------------------------

    def get_last_processed_sha(self) -> str | None:
        """Return the SHA of the last processed changelog commit, or None."""
        row = self.conn.execute(
            "SELECT value FROM sync_state WHERE key = 'last_changelog_sha'"
        ).fetchone()
        return row["value"] if row else None

    def set_last_processed_sha(self, sha: str) -> None:
        self.conn.execute(
            """
            INSERT INTO sync_state (key, value) VALUES ('last_changelog_sha', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (sha,),
        )
        self.conn.commit()

    # -- feature tracking -----------------------------------------------------

    def is_feature_processed(self, feature_id: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM processed_features WHERE feature_id = ?",
            (feature_id,),
        ).fetchone()
        return row is not None

    def mark_feature_processed(
        self, feature: Feature, tutorial_path: str
    ) -> None:
        self.conn.execute(
            """
            INSERT OR IGNORE INTO processed_features
                (feature_id, title, release_version, release_date, tutorial_path)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                feature.id,
                feature.title,
                feature.release_version,
                feature.release_date,
                tutorial_path,
            ),
        )
        self.conn.commit()

    def get_all_processed(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM processed_features ORDER BY processed_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def count_processed(self) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) as cnt FROM processed_features"
        ).fetchone()
        return row["cnt"]
