# Adding a source plugin

A source plugin teaches Tentacles a new kind of URL. You do **not** edit `cli.py` or `web.py` to do it. You add a class, register it, and write tests.

This walkthrough adds a fictional `reddit` source. Reddit already exposes RSS (`https://www.reddit.com/r/python/.rss`), so the plugin is mostly URL rewriting — the same trick YouTube uses.

## 1. Create `src/tentacles/sources/reddit.py`

```python
"""Subscribe to a subreddit via its public RSS feed."""

from urllib.parse import urlparse

from tentacles.models import ParsedFeed
from tentacles.sources.base import SourcePlugin, registry
from tentacles.sources.rss import parse_feed_document


@registry.register
class RedditSource(SourcePlugin):
    name = "reddit"
    label = "Reddit"

    def can_handle(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        return host in {"reddit.com", "www.reddit.com", "old.reddit.com"}

    def prepare_url(self, url: str, fetcher) -> str:
        parsed = urlparse(url)
        path = parsed.path.rstrip("/")
        if path.endswith(".rss"):
            return url
        return f"https://www.reddit.com{path}.rss"

    def parse(self, url: str, content: str) -> ParsedFeed:
        feed = parse_feed_document(url, content, source_type="reddit")
        return feed
```

## 2. Import it so it registers

In `src/tentacles/sources/__init__.py` add:

```python
from tentacles.sources import reddit as _reddit  # noqa: F401
```

Python only runs `@registry.register` when the module is imported.

## 3. Add a fixture and a test

Put a tiny RSS file in `src/tentacles/fixtures/reddit_sample.xml`. In `tests/test_reddit.py`:

```python
from tentacles.sources.reddit import RedditSource

def test_prepare_url_adds_rss(fetcher):
    plugin = RedditSource()
    assert plugin.prepare_url("https://www.reddit.com/r/python", fetcher).endswith(".rss")
```

Wire the fixture URL into the `fetcher` mapping in `tests/conftest.py` if you also test `subscribe`.

## 4. Run the checks

```bash
pytest
tentacles sources   # should now list reddit
```

## Design rules

- **`can_handle`** should be cheap (string checks only). Do not download anything there.
- **`prepare_url`** may download (YouTube handles need a page fetch). Return the URL of the document `parse` understands.
- **`parse`** must return a `ParsedFeed`. Reuse `parse_feed_document` when the document is RSS or Atom.
- Keep network I/O in the fetcher. Tests should never need the internet.
- If the new source is not RSS (JSON APIs, HTML scraping), parse that format in the plugin and still return `ParsedFeed`. The rest of Tentacles will not care.
