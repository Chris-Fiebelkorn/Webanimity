from tentacles.sources import registry
from tentacles.sources.rss import parse_feed_document

from tests.helpers import RSS_URL, fixture_text


def test_plugins_are_registered():
    assert set(registry.names()) == {"rss", "podcast", "youtube"}


def test_detect_youtube_before_rss():
    plugin = registry.detect("https://www.youtube.com/@veritasium")
    assert plugin.name == "youtube"


def test_detect_defaults_to_rss():
    assert registry.detect("https://example.com/index.xml").name == "rss"


def test_rss_parses_title_and_items():
    feed = parse_feed_document(RSS_URL, fixture_text("rss_sample.xml"), "rss")
    assert feed.title == "Example News"
    assert feed.site_url == "https://example.com/"
    assert len(feed.entries) == 2
    assert feed.entries[0].title.startswith("Octopuses")
    assert feed.entries[1].guid.startswith("urn:uuid:")


def test_unknown_source_type_mentions_installed_plugins():
    try:
        registry.get("reddit")
    except Exception as exc:
        assert "rss" in str(exc)
        assert "youtube" in str(exc)
    else:
        raise AssertionError("expected TentaclesError")
