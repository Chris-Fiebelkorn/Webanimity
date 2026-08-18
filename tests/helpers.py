"""Constants and helpers shared by tests (imported explicitly, unlike fixtures)."""

from tentacles.service import FIXTURES_DIR

RSS_URL = "https://example.com/news.xml"
PODCAST_URL = "https://example.com/show.xml"
YOUTUBE_FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=UCDEMOCHANNELID000000"
YOUTUBE_HANDLE_URL = "https://www.youtube.com/@demohandle"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/UCDEMOCHANNELID000000"


def fixture_text(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")
