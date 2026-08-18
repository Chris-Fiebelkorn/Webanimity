"""SQLite persistence for Tentacles.

SQLite is a database that lives in a single file. You do not run a separate
server. That makes it perfect for a personal app and for learning:

* ``CREATE TABLE`` defines the shape of the data.
* ``INSERT`` / ``UPDATE`` / ``SELECT`` / ``DELETE`` change or read rows.
* A **parameterized query** (``?`` placeholders) keeps user input from being
  treated as SQL — this is how you avoid SQL injection.

The ``Database`` class is a thin wrapper: the rest of the app never writes SQL.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from tentacles.models import Item, Subscription

SCHEMA = """
CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL,
    site_url TEXT,
    description TEXT,
    last_fetched_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subscription_id INTEGER NOT NULL,
    guid TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT,
    published_at TEXT,
    summary TEXT,
    author TEXT,
    media_url TEXT,
    media_type TEXT,
    is_read INTEGER NOT NULL DEFAULT 0,
    is_starred INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (subscription_id) REFERENCES subscriptions(id) ON DELETE CASCADE,
    UNIQUE (subscription_id, guid)
);

CREATE INDEX IF NOT EXISTS idx_items_subscription ON items(subscription_id);
CREATE INDEX IF NOT EXISTS idx_items_unread ON items(is_read);
CREATE INDEX IF NOT EXISTS idx_items_published ON items(published_at DESC);
"""


def utc_now() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _row_to_subscription(row: sqlite3.Row) -> Subscription:
    keys = row.keys()
    return Subscription(
        id=row["id"],
        url=row["url"],
        title=row["title"],
        source_type=row["source_type"],
        site_url=row["site_url"],
        description=row["description"],
        last_fetched_at=row["last_fetched_at"],
        created_at=row["created_at"],
        unread_count=row["unread_count"] if "unread_count" in keys else 0,
    )


def _row_to_item(row: sqlite3.Row) -> Item:
    keys = row.keys()
    return Item(
        id=row["id"],
        subscription_id=row["subscription_id"],
        guid=row["guid"],
        title=row["title"],
        url=row["url"],
        published_at=row["published_at"],
        summary=row["summary"],
        author=row["author"],
        media_url=row["media_url"],
        media_type=row["media_type"],
        is_read=bool(row["is_read"]),
        is_starred=bool(row["is_starred"]),
        subscription_title=row["subscription_title"] if "subscription_title" in keys else None,
        source_type=row["source_type"] if "source_type" in keys else None,
    )


class Database:
    """Open, migrate, and query the Tentacles SQLite file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # ``check_same_thread=False`` lets Flask reuse the connection across
        # requests in the development server.  A production app would use one
        # connection per request instead.
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def add_subscription(self, sub: Subscription) -> Subscription:
        created = sub.created_at or utc_now()
        cursor = self._conn.execute(
            """
            INSERT INTO subscriptions (url, title, source_type, site_url, description, last_fetched_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sub.url,
                sub.title,
                sub.source_type,
                sub.site_url,
                sub.description,
                sub.last_fetched_at,
                created,
            ),
        )
        self._conn.commit()
        sub.id = int(cursor.lastrowid)
        sub.created_at = created
        return sub

    def update_subscription_meta(self, sub: Subscription) -> None:
        self._conn.execute(
            """
            UPDATE subscriptions
               SET title = ?, site_url = ?, description = ?, last_fetched_at = ?, source_type = ?
             WHERE id = ?
            """,
            (sub.title, sub.site_url, sub.description, sub.last_fetched_at, sub.source_type, sub.id),
        )
        self._conn.commit()

    def get_subscription(self, subscription_id: int) -> Subscription | None:
        row = self._conn.execute(
            """
            SELECT s.*,
                   (SELECT COUNT(*) FROM items i WHERE i.subscription_id = s.id AND i.is_read = 0) AS unread_count
              FROM subscriptions s
             WHERE s.id = ?
            """,
            (subscription_id,),
        ).fetchone()
        return _row_to_subscription(row) if row else None

    def get_subscription_by_url(self, url: str) -> Subscription | None:
        row = self._conn.execute(
            """
            SELECT s.*,
                   (SELECT COUNT(*) FROM items i WHERE i.subscription_id = s.id AND i.is_read = 0) AS unread_count
              FROM subscriptions s
             WHERE s.url = ?
            """,
            (url,),
        ).fetchone()
        return _row_to_subscription(row) if row else None

    def list_subscriptions(self) -> list[Subscription]:
        rows = self._conn.execute(
            """
            SELECT s.*,
                   (SELECT COUNT(*) FROM items i WHERE i.subscription_id = s.id AND i.is_read = 0) AS unread_count
              FROM subscriptions s
             ORDER BY s.title COLLATE NOCASE
            """
        ).fetchall()
        return [_row_to_subscription(row) for row in rows]

    def delete_subscription(self, subscription_id: int) -> bool:
        cursor = self._conn.execute("DELETE FROM subscriptions WHERE id = ?", (subscription_id,))
        self._conn.commit()
        return cursor.rowcount > 0

    def upsert_item(self, item: Item) -> bool:
        """Insert an item if it is new. Return True when a row was inserted."""
        cursor = self._conn.execute(
            """
            INSERT OR IGNORE INTO items (
                subscription_id, guid, title, url, published_at, summary, author,
                media_url, media_type, is_read, is_starred
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.subscription_id,
                item.guid,
                item.title,
                item.url,
                item.published_at,
                item.summary,
                item.author,
                item.media_url,
                item.media_type,
                int(item.is_read),
                int(item.is_starred),
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def get_item(self, item_id: int) -> Item | None:
        row = self._conn.execute(
            """
            SELECT i.*, s.title AS subscription_title, s.source_type AS source_type
              FROM items i
              JOIN subscriptions s ON s.id = i.subscription_id
             WHERE i.id = ?
            """,
            (item_id,),
        ).fetchone()
        return _row_to_item(row) if row else None

    def list_items(
        self,
        *,
        unread: bool | None = None,
        starred: bool | None = None,
        subscription_id: int | None = None,
        limit: int = 50,
    ) -> list[Item]:
        clauses: list[str] = []
        params: list[object] = []
        if unread is True:
            clauses.append("i.is_read = 0")
        elif unread is False:
            clauses.append("i.is_read = 1")
        if starred is True:
            clauses.append("i.is_starred = 1")
        if subscription_id is not None:
            clauses.append("i.subscription_id = ?")
            params.append(subscription_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        rows = self._conn.execute(
            f"""
            SELECT i.*, s.title AS subscription_title, s.source_type AS source_type
              FROM items i
              JOIN subscriptions s ON s.id = i.subscription_id
            {where}
             ORDER BY COALESCE(i.published_at, '') DESC, i.id DESC
             LIMIT ?
            """,
            params,
        ).fetchall()
        return [_row_to_item(row) for row in rows]

    def set_read(self, item_id: int, is_read: bool) -> bool:
        cursor = self._conn.execute(
            "UPDATE items SET is_read = ? WHERE id = ?",
            (int(is_read), item_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def set_starred(self, item_id: int, is_starred: bool) -> bool:
        cursor = self._conn.execute(
            "UPDATE items SET is_starred = ? WHERE id = ?",
            (int(is_starred), item_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def mark_all_read(self, subscription_id: int | None = None) -> int:
        if subscription_id is None:
            cursor = self._conn.execute("UPDATE items SET is_read = 1 WHERE is_read = 0")
        else:
            cursor = self._conn.execute(
                "UPDATE items SET is_read = 1 WHERE is_read = 0 AND subscription_id = ?",
                (subscription_id,),
            )
        self._conn.commit()
        return cursor.rowcount

    def counts(self) -> dict[str, int]:
        unread = self._conn.execute("SELECT COUNT(*) FROM items WHERE is_read = 0").fetchone()[0]
        starred = self._conn.execute("SELECT COUNT(*) FROM items WHERE is_starred = 1").fetchone()[0]
        subscriptions = self._conn.execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0]
        return {
            "unread": int(unread),
            "starred": int(starred),
            "subscriptions": int(subscriptions),
        }
