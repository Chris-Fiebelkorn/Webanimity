"""YouTube subscriptions via the public channel Atom feed.

YouTube still publishes an Atom feed for every channel:

    https://www.youtube.com/feeds/videos.xml?channel_id=UCxxxxxxxx

That means we can follow a channel **without an API key**.  This plugin:

1. Accepts watch pages, ``/channel/UC…`` URLs, ``@handle`` URLs, or the Atom URL itself.
2. Rewrites them to ``videos.xml?channel_id=…``.
3. Parses the Atom document with the same RSS helper as blogs.

Handles (``youtube.com/@veritasium``) require a page fetch to discover the
channel id.  If YouTube changes that HTML, only ``prepare_url`` needs a fix —
``parse`` stays the same.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

from tentacles.errors import ParseError
from tentacles.fetch import FeedFetcher
from tentacles.models import ParsedFeed
from tentacles.sources.base import SourcePlugin, registry
from tentacles.sources.rss import parse_feed_document

# Real channel ids are typically "UC" plus 22 characters.  The lower bound is
# looser so short fixtures and older ids still match.
CHANNEL_ID = r"(UC[\w-]{8,})"
HANDLE_RE = re.compile(r"youtube\.com/@([\w.-]+)", re.IGNORECASE)
CHANNEL_PATH_RE = re.compile(rf"/channel/{CHANNEL_ID}", re.IGNORECASE)
HTML_CHANNEL_ID_RE = re.compile(rf'"channelId":"{CHANNEL_ID}"')
META_CHANNEL_ID_RE = re.compile(
    rf'<meta\s+itemprop="channelId"\s+content="{CHANNEL_ID}"',
    re.IGNORECASE,
)
CANONICAL_RE = re.compile(
    rf'<link\s+rel="canonical"\s+href="[^"]*/channel/{CHANNEL_ID}',
    re.IGNORECASE,
)

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}


def is_youtube_url(url: str) -> bool:
    try:
        host = urlparse(url).netloc.lower()
    except ValueError:
        return False
    if host.startswith("www."):
        host_no_www = host[4:]
    else:
        host_no_www = host
    return host in YOUTUBE_HOSTS or host_no_www in {"youtube.com", "youtu.be"}


def atom_feed_url(channel_id: str) -> str:
    return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"


def extract_channel_id(url: str) -> str | None:
    """Pull a channel id out of a URL when it is already present."""
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    if "channel_id" in query and query["channel_id"]:
        candidate = query["channel_id"][0]
        if candidate.startswith("UC"):
            return candidate
    match = CHANNEL_PATH_RE.search(url)
    if match:
        return match.group(1)
    return None


def extract_channel_id_from_html(html: str) -> str | None:
    for pattern in (HTML_CHANNEL_ID_RE, META_CHANNEL_ID_RE, CANONICAL_RE):
        match = pattern.search(html)
        if match:
            return match.group(1)
    return None


@registry.register
class YouTubeSource(SourcePlugin):
    """Follow a YouTube channel as if it were an RSS feed."""

    name = "youtube"
    label = "YouTube"

    def can_handle(self, url: str) -> bool:
        return is_youtube_url(url)

    def prepare_url(self, url: str, fetcher: FeedFetcher) -> str:
        parsed = urlparse(url)
        if parsed.path.rstrip("/").endswith("videos.xml") and "channel_id" in parse_qs(parsed.query):
            return url

        channel_id = extract_channel_id(url)
        if channel_id:
            return atom_feed_url(channel_id)

        if HANDLE_RE.search(url) or is_youtube_url(url):
            html = fetcher.get(url)
            channel_id = extract_channel_id_from_html(html)
            if channel_id:
                return atom_feed_url(channel_id)

        raise ParseError(
            "Could not find a YouTube channel id in that URL. "
            "Try a link like https://www.youtube.com/channel/UCxxxxxxxx "
            "or the Atom feed https://www.youtube.com/feeds/videos.xml?channel_id=UCxxxxxxxx"
        )

    def parse(self, url: str, content: str) -> ParsedFeed:
        feed = parse_feed_document(url, content, source_type="youtube")
        if not feed.title:
            feed.title = "YouTube channel"
        return feed
