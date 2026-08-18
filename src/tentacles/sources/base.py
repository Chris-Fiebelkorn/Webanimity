"""Plugin interface and registry for feed sources.

A **plugin** is a small class that knows how to:

1. Recognize URLs it can handle (``can_handle``).
2. Rewrite a user-facing URL into a fetchable feed URL (``prepare_url``).
3. Turn the downloaded document into a ``ParsedFeed`` (``parse``).

The **registry** is a dictionary that maps a name (``"rss"``, ``"podcast"``,
``"youtube"``) to one plugin instance.  New source types register themselves
with the ``@register`` decorator — they do not edit a giant ``if/elif`` chain.

To add a source, copy ``docs/adding-a-source.md``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from tentacles.errors import TentaclesError
from tentacles.fetch import FeedFetcher
from tentacles.models import ParsedFeed


class SourcePlugin(ABC):
    """Base class every feed source must implement.

    ``ABC`` means “abstract base class”: Python will refuse to instantiate a
    subclass that forgets ``can_handle`` or ``parse``.
    """

    name: str
    label: str

    def can_handle(self, url: str) -> bool:
        """Return True if this plugin should be tried for ``url``."""
        return False

    def prepare_url(self, url: str, fetcher: FeedFetcher) -> str:
        """Rewrite a human URL into the document we should actually download.

        RSS feeds usually need no rewrite.  YouTube turns a channel page into
        an Atom feed URL.  The default is “do nothing.”
        """
        return url

    @abstractmethod
    def parse(self, url: str, content: str) -> ParsedFeed:
        """Turn downloaded text into a ``ParsedFeed``."""


class SourceRegistry:
    """Name → plugin, plus helpers for auto-detection."""

    def __init__(self) -> None:
        self._plugins: dict[str, SourcePlugin] = {}

    def register(self, plugin_cls: type[SourcePlugin]) -> type[SourcePlugin]:
        """Decorator: ``@registry.register`` on a plugin class."""
        plugin = plugin_cls()
        if not getattr(plugin, "name", None):
            raise TentaclesError(f"{plugin_cls.__name__} must set a class-level name")
        self._plugins[plugin.name] = plugin
        return plugin_cls

    def get(self, name: str) -> SourcePlugin:
        try:
            return self._plugins[name]
        except KeyError as exc:
            known = ", ".join(sorted(self._plugins)) or "(none)"
            raise TentaclesError(f"Unknown source type {name!r}. Installed: {known}") from exc

    def names(self) -> list[str]:
        return sorted(self._plugins)

    def all(self) -> list[SourcePlugin]:
        return [self._plugins[name] for name in self.names()]

    def detect(self, url: str) -> SourcePlugin:
        """Pick the first plugin that claims this URL, defaulting to RSS."""
        for plugin in self.all():
            if plugin.name == "rss":
                continue
            if plugin.can_handle(url):
                return plugin
        return self.get("rss")


# The single shared registry.  Plugin modules import this object and decorate
# their classes with ``@registry.register``.
registry = SourceRegistry()
