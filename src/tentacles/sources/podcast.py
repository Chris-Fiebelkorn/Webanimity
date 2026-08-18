"""Podcast feeds are RSS feeds with audio enclosures.

We still use feedparser (via ``rss.parse_feed_document``).  The only extra
behavior is labeling the result as ``podcast`` so the UI can show a player.
"""

from __future__ import annotations

from tentacles.models import ParsedFeed
from tentacles.sources.base import SourcePlugin, registry
from tentacles.sources.rss import parse_feed_document


@registry.register
class PodcastSource(SourcePlugin):
    """RSS feeds whose entries include audio files."""

    name = "podcast"
    label = "Podcast"

    def can_handle(self, url: str) -> bool:
        # A URL alone cannot tell us “this is a podcast.”  Auto-detect happens
        # after parsing, in ``service.maybe_upgrade_to_podcast``.
        lowered = url.lower()
        return "podcasts.apple.com" in lowered or "podcast" in lowered

    def parse(self, url: str, content: str) -> ParsedFeed:
        return parse_feed_document(url, content, source_type="podcast")
