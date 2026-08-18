from tentacles.errors import TentaclesError
from tentacles.opml import parse_opml
from tentacles.service import FIXTURES_DIR

from tests.helpers import PODCAST_URL, RSS_URL, YOUTUBE_FEED_URL, fixture_text


def test_subscribe_rss_and_unread_count(app):
    sub, count = app.subscribe(RSS_URL)
    assert count == 2
    assert sub.source_type == "rss"
    assert sub.title == "Example News"
    unread = app.list_items(unread=True)
    assert len(unread) == 2


def test_duplicate_subscribe_is_rejected(app):
    app.subscribe(RSS_URL)
    try:
        app.subscribe(RSS_URL)
    except TentaclesError as exc:
        assert "Already subscribed" in str(exc)
    else:
        raise AssertionError("expected TentaclesError")


def test_podcast_auto_upgrade(app):
    sub, count = app.subscribe(PODCAST_URL)
    assert sub.source_type == "podcast"
    assert count == 2
    item = app.list_items(subscription_id=sub.id)[0]
    assert item.is_audio


def test_refresh_does_not_duplicate(app):
    app.subscribe(RSS_URL)
    results = app.refresh()
    assert results[0][1] == 0
    assert len(app.list_items()) == 2


def test_mark_read_and_star(app):
    app.subscribe(RSS_URL)
    item = app.list_items(unread=True)[0]
    app.mark_read(item.id)
    assert app.get_item(item.id).is_read
    starred = app.toggle_star(item.id)
    assert starred.is_starred
    assert app.counts()["unread"] == 1
    assert app.counts()["starred"] == 1


def test_unsubscribe_removes_items(app):
    sub, _ = app.subscribe(RSS_URL)
    app.unsubscribe(sub.id)
    assert app.list_subscriptions() == []
    assert app.list_items() == []


def test_catchup(app):
    app.subscribe(RSS_URL)
    assert app.mark_all_read() == 2
    assert app.list_items(unread=True) == []


def test_youtube_subscribe_via_atom_url(app):
    sub, count = app.subscribe(YOUTUBE_FEED_URL)
    assert sub.source_type == "youtube"
    assert count == 1
    item = app.list_items()[0]
    assert item.is_video


def test_import_opml(app):
    imported = app.import_opml(content=fixture_text("subscriptions.opml"))
    assert len(imported) == 2
    titles = {sub.title for sub, _ in imported}
    assert "Example News" in titles
    assert "Deep Sea Dispatch" in titles


def test_export_opml_round_trip(app):
    app.subscribe(RSS_URL)
    xml = app.export_opml()
    feeds = parse_opml(xml)
    assert feeds[0]["url"] == RSS_URL


def test_load_demo_uses_bundled_fixtures(app):
    loaded = app.load_demo()
    assert len(loaded) == 3
    types = {sub.source_type for sub, _ in loaded}
    assert types == {"rss", "podcast", "youtube"}
    assert (FIXTURES_DIR / "rss_sample.xml").is_file()
