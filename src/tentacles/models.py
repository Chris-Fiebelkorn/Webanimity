"""Data shapes used throughout Tentacles.

A **dataclass** is a class whose main job is to hold data. Python fills in
``__init__`` and ``__repr__`` for us, so we can focus on the fields.

Two vocabulary words show up everywhere:

* **Subscription** — a feed you follow (a blog, a podcast, a channel).
* **Item** — one entry inside that feed (an article, an episode, a video).
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ParsedEntry:
    """One entry produced by a source plugin, before it is saved to the database."""

    guid: str
    title: str
    url: str | None = None
    published_at: str | None = None
    summary: str | None = None
    author: str | None = None
    media_url: str | None = None
    media_type: str | None = None


@dataclass
class ParsedFeed:
    """A whole feed produced by a source plugin, before it is saved."""

    title: str
    source_type: str
    site_url: str | None = None
    description: str | None = None
    entries: list[ParsedEntry] = field(default_factory=list)


@dataclass
class Subscription:
    """A feed the user has chosen to follow."""

    url: str
    title: str
    source_type: str
    id: int | None = None
    site_url: str | None = None
    description: str | None = None
    last_fetched_at: str | None = None
    created_at: str | None = None
    unread_count: int = 0


@dataclass
class Item:
    """One article, episode, or video belonging to a subscription."""

    subscription_id: int
    guid: str
    title: str
    id: int | None = None
    url: str | None = None
    published_at: str | None = None
    summary: str | None = None
    author: str | None = None
    media_url: str | None = None
    media_type: str | None = None
    is_read: bool = False
    is_starred: bool = False
    subscription_title: str | None = None
    source_type: str | None = None

    @property
    def is_audio(self) -> bool:
        """True when this item has a playable audio enclosure (a podcast episode)."""
        if not self.media_url:
            return False
        if self.media_type and self.media_type.startswith("audio"):
            return True
        return self.media_url.lower().endswith((".mp3", ".m4a", ".ogg", ".opus"))

    @property
    def is_video(self) -> bool:
        """True when this item looks like a video (YouTube or a video enclosure)."""
        if self.source_type == "youtube":
            return True
        if not self.media_url:
            return False
        if self.media_type and self.media_type.startswith("video"):
            return True
        return False
