from tentacles.sources.youtube import (
    YouTubeSource,
    atom_feed_url,
    extract_channel_id,
    extract_channel_id_from_html,
    is_youtube_url,
)

from tests.helpers import YOUTUBE_CHANNEL_URL, YOUTUBE_FEED_URL, YOUTUBE_HANDLE_URL, fixture_text


def test_url_detection():
    assert is_youtube_url("https://www.youtube.com/@veritasium")
    assert is_youtube_url("https://youtu.be/dQw4w9wgGcQ")
    assert not is_youtube_url("https://example.com/feed.xml")


def test_extract_channel_id_from_channel_and_atom_urls():
    assert extract_channel_id(YOUTUBE_CHANNEL_URL) == "UCDEMOCHANNELID000000"
    assert extract_channel_id(YOUTUBE_FEED_URL) == "UCDEMOCHANNELID000000"


def test_extract_channel_id_from_html_fixture():
    html = fixture_text("youtube_channel.html")
    assert extract_channel_id_from_html(html) == "UCDEMOCHANNELID000000"


def test_prepare_url_rewrites_channel_without_fetching(fetcher):
    plugin = YouTubeSource()
    url = plugin.prepare_url(YOUTUBE_CHANNEL_URL, fetcher)
    assert url == atom_feed_url("UCDEMOCHANNELID000000")
    assert fetcher.requested == []


def test_prepare_url_resolves_handle(fetcher):
    plugin = YouTubeSource()
    url = plugin.prepare_url(YOUTUBE_HANDLE_URL, fetcher)
    assert url == YOUTUBE_FEED_URL
    assert fetcher.requested == [YOUTUBE_HANDLE_URL]


def test_parse_youtube_atom():
    plugin = YouTubeSource()
    feed = plugin.parse(YOUTUBE_FEED_URL, fixture_text("youtube_atom.xml"))
    assert feed.source_type == "youtube"
    assert feed.title == "Demo Channel"
    assert len(feed.entries) == 1
    assert "octopus" in feed.entries[0].title.lower()
