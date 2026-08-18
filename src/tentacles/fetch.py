"""Download feed documents from the internet.

The rest of Tentacles never calls ``requests`` directly.  Instead it talks to
anything that looks like a ``FeedFetcher`` — a class with a ``get(url)`` method.

That tiny interface is **dependency injection**: tests can pass a fake fetcher
that returns XML from disk, so we do not need the network to verify parsing.
"""

from __future__ import annotations

from typing import Protocol

import requests

from tentacles.errors import FetchError

DEFAULT_USER_AGENT = "Tentacles/0.1 (+https://github.com/Chris-Fiebelkorn/Webanimity)"


class FeedFetcher(Protocol):
    """Anything that can return the text of a URL."""

    def get(self, url: str) -> str: ...


class HttpFetcher:
    """Real HTTP client used when you run Tentacles normally."""

    def __init__(self, timeout: float = 20.0, user_agent: str = DEFAULT_USER_AGENT) -> None:
        self.timeout = timeout
        self.user_agent = user_agent

    def get(self, url: str) -> str:
        try:
            response = requests.get(
                url,
                timeout=self.timeout,
                headers={"User-Agent": self.user_agent, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.8, */*;q=0.5"},
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise FetchError(f"Could not download {url}: {exc}") from exc
        # Some feeds forget to declare their encoding.  ``apparent_encoding``
        # lets requests guess from the bytes, which is more reliable than
        # assuming UTF-8 for every site on the internet.
        if not response.encoding:
            response.encoding = response.apparent_encoding
        return response.text


class MappingFetcher:
    """A fetcher backed by a dictionary — used in tests and the demo command."""

    def __init__(self, mapping: dict[str, str]) -> None:
        self.mapping = mapping
        self.requested: list[str] = []

    def get(self, url: str) -> str:
        self.requested.append(url)
        if url not in self.mapping:
            raise FetchError(f"No fixture content for {url}")
        return self.mapping[url]
