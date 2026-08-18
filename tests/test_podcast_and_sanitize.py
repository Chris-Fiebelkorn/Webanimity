from tentacles.sanitize import html_to_text, sanitize_html
from tentacles.sources.rss import has_audio_enclosure, parse_feed_document

from tests.helpers import PODCAST_URL, fixture_text


def test_podcast_entries_have_audio_enclosures():
    feed = parse_feed_document(PODCAST_URL, fixture_text("podcast_sample.xml"), "rss")
    assert has_audio_enclosure(feed)
    assert feed.entries[0].media_url.endswith("ep1.mp3")
    assert feed.entries[0].media_type == "audio/mpeg"


def test_sanitize_strips_script_tags():
    raw = "<p>Hello</p><script>alert('xss')</script><a href=\"javascript:alert(1)\">x</a>"
    safe = sanitize_html(raw)
    assert "<script>" not in safe
    assert "javascript:" not in safe
    assert "Hello" in safe


def test_sanitize_keeps_safe_links():
    safe = sanitize_html('<a href="https://example.com">ok</a>')
    assert 'href="https://example.com"' in safe
    assert 'rel="noopener noreferrer"' in safe


def test_html_to_text_flattens_markup():
    assert html_to_text("<p>Own your <strong>reading</strong> list.</p>") == "Own your reading list."
