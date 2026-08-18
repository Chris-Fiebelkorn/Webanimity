"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from tentacles.db import Database
from tentacles.fetch import MappingFetcher
from tentacles.service import Tentacles
from tests.helpers import (
    PODCAST_URL,
    RSS_URL,
    YOUTUBE_CHANNEL_URL,
    YOUTUBE_FEED_URL,
    YOUTUBE_HANDLE_URL,
    fixture_text,
)


@pytest.fixture
def fetcher() -> MappingFetcher:
    return MappingFetcher(
        {
            RSS_URL: fixture_text("rss_sample.xml"),
            PODCAST_URL: fixture_text("podcast_sample.xml"),
            YOUTUBE_FEED_URL: fixture_text("youtube_atom.xml"),
            YOUTUBE_HANDLE_URL: fixture_text("youtube_channel.html"),
            YOUTUBE_CHANNEL_URL: fixture_text("youtube_channel.html"),
        }
    )


@pytest.fixture
def app(tmp_path: Path, fetcher: MappingFetcher) -> Tentacles:
    return Tentacles(Database(tmp_path / "tentacles.db"), fetcher=fetcher)
