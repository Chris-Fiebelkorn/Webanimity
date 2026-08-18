"""The shared application brain.

Both the command-line interface and the web UI call this class.  Keeping
"what the app does" in one place means:

* The CLI and the website cannot drift apart.
* Tests can exercise real behavior without HTTP or argparse.

If you are learning, read this file after ``models.py`` and ``sources/base.py``.
"""

from __future__ import annotations

from pathlib import Path

from tentacles.db import Database, utc_now
from tentacles.errors import NotFoundError, TentaclesError
from tentacles.fetch import FeedFetcher, HttpFetcher, MappingFetcher
from tentacles.models import Item, ParsedFeed, Subscription
from tentacles.opml import build_opml, parse_opml, parse_opml_file
from tentacles.sources import registry
from tentacles.sources.rss import has_audio_enclosure

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

DEMO_FEEDS = (
    {
        "url": "https://example.com/news.xml",
        "file": "rss_sample.xml",
        "source_type": "rss",
    },
    {
        "url": "https://example.com/show.xml",
        "file": "podcast_sample.xml",
        "source_type": "podcast",
    },
    {
        "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCDEMOCHANNELID000000",
        "file": "youtube_atom.xml",
        "source_type": "youtube",
    },
)


def maybe_upgrade_to_podcast(parsed: ParsedFeed) -> ParsedFeed:
    """If an RSS feed has audio files, treat it as a podcast."""
    if parsed.source_type == "rss" and has_audio_enclosure(parsed):
        parsed.source_type = "podcast"
    return parsed


class Tentacles:
    """Subscribe, refresh, and read items through one object."""

    def __init__(self, db: Database, fetcher: FeedFetcher | None = None) -> None:
        self.db = db
        self.fetcher = fetcher or HttpFetcher()

    def subscribe(self, url: str, source_type: str = "auto") -> tuple[Subscription, int]:
        """Add a feed and import its current items.

        Returns ``(subscription, new_item_count)``.
        """
        url = url.strip()
        if not url:
            raise TentaclesError("Please provide a feed URL.")
        existing = self.db.get_subscription_by_url(url)
        if existing:
            raise TentaclesError(f"Already subscribed to {url} (id {existing.id}).")

        plugin = registry.detect(url) if source_type == "auto" else registry.get(source_type)
        fetch_url = plugin.prepare_url(url, self.fetcher)
        content = self.fetcher.get(fetch_url)
        parsed = maybe_upgrade_to_podcast(plugin.parse(fetch_url, content))

        # Store the fetchable URL so later refreshes skip handle-resolution.
        stored_url = fetch_url if plugin.name == "youtube" else url
        if stored_url != url:
            clash = self.db.get_subscription_by_url(stored_url)
            if clash:
                raise TentaclesError(f"Already subscribed to {stored_url} (id {clash.id}).")

        sub = self.db.add_subscription(
            Subscription(
                url=stored_url,
                title=parsed.title,
                source_type=parsed.source_type,
                site_url=parsed.site_url,
                description=parsed.description,
                last_fetched_at=utc_now(),
            )
        )
        new_items = self._save_entries(sub, parsed)
        return sub, new_items

    def import_content(self, url: str, content: str, source_type: str = "auto") -> tuple[Subscription, int]:
        """Subscribe using already-downloaded XML (demo data and tests)."""
        plugin = registry.detect(url) if source_type == "auto" else registry.get(source_type)
        parsed = maybe_upgrade_to_podcast(plugin.parse(url, content))
        existing = self.db.get_subscription_by_url(url)
        if existing:
            raise TentaclesError(f"Already subscribed to {url} (id {existing.id}).")
        sub = self.db.add_subscription(
            Subscription(
                url=url,
                title=parsed.title,
                source_type=parsed.source_type,
                site_url=parsed.site_url,
                description=parsed.description,
                last_fetched_at=utc_now(),
            )
        )
        return sub, self._save_entries(sub, parsed)

    def refresh(self, subscription_id: int | None = None) -> list[tuple[Subscription, int]]:
        """Fetch one subscription, or every subscription.  Return new-item counts."""
        if subscription_id is None:
            subs = self.db.list_subscriptions()
        else:
            sub = self.db.get_subscription(subscription_id)
            if sub is None:
                raise NotFoundError(f"No subscription with id {subscription_id}.")
            subs = [sub]

        results: list[tuple[Subscription, int]] = []
        for sub in subs:
            plugin = registry.get(sub.source_type)
            fetch_url = plugin.prepare_url(sub.url, self.fetcher)
            content = self.fetcher.get(fetch_url)
            parsed = maybe_upgrade_to_podcast(plugin.parse(fetch_url, content))
            sub.title = parsed.title or sub.title
            sub.site_url = parsed.site_url or sub.site_url
            sub.description = parsed.description or sub.description
            sub.source_type = parsed.source_type
            sub.last_fetched_at = utc_now()
            self.db.update_subscription_meta(sub)
            results.append((sub, self._save_entries(sub, parsed)))
        return results

    def _save_entries(self, sub: Subscription, parsed: ParsedFeed) -> int:
        assert sub.id is not None
        added = 0
        for entry in parsed.entries:
            item = Item(
                subscription_id=sub.id,
                guid=entry.guid,
                title=entry.title,
                url=entry.url,
                published_at=entry.published_at,
                summary=entry.summary,
                author=entry.author,
                media_url=entry.media_url,
                media_type=entry.media_type,
            )
            if self.db.upsert_item(item):
                added += 1
        return added

    def unsubscribe(self, subscription_id: int) -> Subscription:
        sub = self.db.get_subscription(subscription_id)
        if sub is None:
            raise NotFoundError(f"No subscription with id {subscription_id}.")
        self.db.delete_subscription(subscription_id)
        return sub

    def list_subscriptions(self) -> list[Subscription]:
        return self.db.list_subscriptions()

    def get_subscription(self, subscription_id: int) -> Subscription:
        sub = self.db.get_subscription(subscription_id)
        if sub is None:
            raise NotFoundError(f"No subscription with id {subscription_id}.")
        return sub

    def list_items(
        self,
        *,
        unread: bool | None = None,
        starred: bool | None = None,
        subscription_id: int | None = None,
        limit: int = 50,
    ) -> list[Item]:
        return self.db.list_items(
            unread=unread,
            starred=starred,
            subscription_id=subscription_id,
            limit=limit,
        )

    def get_item(self, item_id: int) -> Item:
        item = self.db.get_item(item_id)
        if item is None:
            raise NotFoundError(f"No item with id {item_id}.")
        return item

    def mark_read(self, item_id: int, is_read: bool = True) -> Item:
        if not self.db.set_read(item_id, is_read):
            raise NotFoundError(f"No item with id {item_id}.")
        return self.get_item(item_id)

    def toggle_star(self, item_id: int) -> Item:
        item = self.get_item(item_id)
        self.db.set_starred(item_id, not item.is_starred)
        return self.get_item(item_id)

    def mark_all_read(self, subscription_id: int | None = None) -> int:
        if subscription_id is not None:
            self.get_subscription(subscription_id)
        return self.db.mark_all_read(subscription_id)

    def counts(self) -> dict[str, int]:
        return self.db.counts()

    def import_opml(self, path: str | Path | None = None, content: str | None = None) -> list[tuple[Subscription, int]]:
        if content is not None:
            feeds = parse_opml(content)
        elif path is not None:
            feeds = parse_opml_file(path)
        else:
            raise TentaclesError("Provide an OPML file path or content.")
        imported: list[tuple[Subscription, int]] = []
        for feed in feeds:
            if self.db.get_subscription_by_url(feed["url"]):
                continue
            imported.append(self.subscribe(feed["url"], source_type="auto"))
        return imported

    def export_opml(self) -> str:
        feeds = [
            {"url": sub.url, "title": sub.title, "site_url": sub.site_url or ""}
            for sub in self.db.list_subscriptions()
        ]
        return build_opml(feeds)

    def load_demo(self) -> list[tuple[Subscription, int]]:
        """Install bundled sample feeds so you can explore without the internet."""
        mapping = {
            item["url"]: (FIXTURES_DIR / item["file"]).read_text(encoding="utf-8")
            for item in DEMO_FEEDS
        }
        # Swap in a mapping fetcher only for this call so demo data never hits
        # the network, even if the app was constructed with HttpFetcher.
        original = self.fetcher
        self.fetcher = MappingFetcher(mapping)
        try:
            loaded: list[tuple[Subscription, int]] = []
            for item in DEMO_FEEDS:
                if self.db.get_subscription_by_url(item["url"]):
                    continue
                loaded.append(self.subscribe(item["url"], source_type=item["source_type"]))
            return loaded
        finally:
            self.fetcher = original


def default_db_path() -> Path:
    """Honor ``TENTACLES_DB``, otherwise store data in ``~/.tentacles/``."""
    import os

    override = os.environ.get("TENTACLES_DB")
    if override:
        return Path(override)
    return Path.home() / ".tentacles" / "tentacles.db"


def open_app(db_path: str | Path | None = None, fetcher: FeedFetcher | None = None) -> Tentacles:
    path = Path(db_path) if db_path else default_db_path()
    return Tentacles(Database(path), fetcher=fetcher)
