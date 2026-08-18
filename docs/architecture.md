# Architecture

Tentacles is a **hexagon** with two adapters (CLI and web) around one application service.

```
  argparse CLI          Flask + Jinja
        \                  /
         \                /
          v              v
           Tentacles service
          /      |       \
         v       v        v
       Database  Fetcher   Source plugins
       (SQLite)  (HTTP)    (rss, podcast, youtube)
```

## Layers

1. **Models** — plain dataclasses. No SQLite, no HTTP.
2. **Database** — the only file that contains SQL.
3. **Sources** — the only files that know RSS/YouTube URL quirks.
4. **Service** — use cases: subscribe, refresh, mark read, import OPML.
5. **CLI / web** — parse input, call the service, show the result.

Keeping SQL out of Flask routes (and out of argparse handlers) means you can test “subscribe to a feed” without starting a server.

## Plugin registry

```python
@registry.register
class YouTubeSource(SourcePlugin):
    name = "youtube"
    def can_handle(self, url: str) -> bool: ...
    def prepare_url(self, url: str, fetcher) -> str: ...
    def parse(self, url: str, content: str) -> ParsedFeed: ...
```

`registry.detect(url)` asks every plugin except RSS, then falls back to RSS. After parsing, the service may relabel an RSS feed as a podcast if it finds audio enclosures.

## YouTube without an API key

YouTube still publishes Atom for a channel:

`https://www.youtube.com/feeds/videos.xml?channel_id=UC…`

The YouTube plugin only has to turn a human URL into that feed, then reuse the RSS parser. If Google changes channel HTML, fix `prepare_url`; `parse` stays the same.

## Persistence

Two tables: `subscriptions` and `items`. Items are unique on `(subscription_id, guid)` so a refresh never duplicates a post. Deleting a subscription `CASCADE`s to its items (`PRAGMA foreign_keys = ON`).

## Security notes for learners

- SQL is parameterized (`?` placeholders) to avoid injection.
- Feed HTML is sanitized before the templates mark it `|safe`.
- This is a **local** app. The Flask secret key is a development default; do not expose `tentacles serve` to the public internet without real session security and CSRF protection.
