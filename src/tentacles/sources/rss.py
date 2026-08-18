"""RSS and Atom parsing, shared by the RSS and podcast plugins.

`feedparser` understands RSS 0.9/1.0/2.0 and Atom.  We convert its loosely
typed result into our own ``ParsedFeed`` / ``ParsedEntry`` dataclasses so the
rest of Tentacles never depends on feedparser's attribute soup.
"""

from __future__ import annotations

from datetime import datetime, timezone
from time import struct_time

import feedparser

from tentacles.errors import ParseError
from tentacles.models import ParsedEntry, ParsedFeed
from tentacles.sources.base import SourcePlugin, registry


def _struct_time_to_iso(value: struct_time | None) -> str | None:
    if value is None:
        return None
    dt = datetime(*value[:6], tzinfo=timezone.utc)
    return dt.isoformat()


def _entry_guid(entry: feedparser.FeedParserDict) -> str:
    """A stable identity for an entry so refreshes do not create duplicates.

    Feeds are supposed to set ``<guid>`` (RSS) or ``<id>`` (Atom).  When they
    do not, the permalink is the next-best unique value.
    """
    guid = entry.get("id") or entry.get("guid") or entry.get("link")
    if not guid:
        title = entry.get("title") or ""
        published = entry.get("published") or entry.get("updated") or ""
        guid = f"{title}::{published}"
    return str(guid)


def _first_enclosure(entry: feedparser.FeedParserDict) -> tuple[str | None, str | None]:
    """Return (url, mime_type) for the first enclosure, if any.

    Podcasts attach audio with RSS ``<enclosure>``.  YouTube and some blogs
    attach video the same way.  ``media_content`` is the Atom/Media RSS variant.
    """
    for enclosure in entry.get("enclosures") or []:
        href = enclosure.get("href") or enclosure.get("url")
        mime = enclosure.get("type")
        if href:
            return str(href), (str(mime) if mime else None)
    for media in entry.get("media_content") or []:
        href = media.get("url")
        mime = media.get("type")
        if href:
            return str(href), (str(mime) if mime else None)
    return None, None


def _summary(entry: feedparser.FeedParserDict) -> str | None:
    if entry.get("summary"):
        return str(entry.summary)
    content = entry.get("content")
    if content:
        return str(content[0].get("value") or "")
    return None


def parse_feed_document(url: str, content: str, source_type: str) -> ParsedFeed:
    """Parse RSS/Atom text into a ``ParsedFeed`` of the given source type."""
    parsed = feedparser.parse(content)
    feed = parsed.feed
    title = feed.get("title") or url
    entries: list[ParsedEntry] = []
    for entry in parsed.entries:
        media_url, media_type = _first_enclosure(entry)
        entries.append(
            ParsedEntry(
                guid=_entry_guid(entry),
                title=str(entry.get("title") or "(untitled)"),
                url=str(entry.get("link")) if entry.get("link") else None,
                published_at=_struct_time_to_iso(
                    entry.get("published_parsed") or entry.get("updated_parsed")
                ),
                summary=_summary(entry),
                author=str(entry.get("author")) if entry.get("author") else None,
                media_url=media_url,
                media_type=media_type,
            )
        )
    if parsed.bozo and not entries and not feed.get("title"):
        reason = getattr(parsed, "bozo_exception", "malformed feed")
        raise ParseError(f"Could not parse feed at {url}: {reason}")
    return ParsedFeed(
        title=str(title),
        source_type=source_type,
        site_url=str(feed.get("link")) if feed.get("link") else None,
        description=str(feed.get("subtitle") or feed.get("description") or "") or None,
        entries=entries,
    )


def has_audio_enclosure(feed: ParsedFeed) -> bool:
    return any(
        (entry.media_type and entry.media_type.startswith("audio"))
        or (entry.media_url and entry.media_url.lower().endswith((".mp3", ".m4a", ".ogg", ".opus")))
        for entry in feed.entries
    )


@registry.register
class RSSSource(SourcePlugin):
    """Generic RSS/Atom blogs and news feeds."""

    name = "rss"
    label = "RSS / Atom"

    def can_handle(self, url: str) -> bool:
        # RSS is the default; ``registry.detect`` skips this and falls back to it.
        return True

    def parse(self, url: str, content: str) -> ParsedFeed:
        return parse_feed_document(url, content, source_type="rss")
