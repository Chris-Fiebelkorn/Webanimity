"""Strip dangerous HTML that arrives inside feed summaries.

Feed authors can put arbitrary HTML in ``<description>``.  If we rendered that
unchanged, a malicious feed could run JavaScript in your browser (an XSS
attack).  This module rebuilds a document from an **allow-list** of tags.

The implementation uses the standard-library ``html.parser`` so you can read
every line — no extra dependency required.
"""

from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlparse

ALLOWED_TAGS = {
    "p",
    "br",
    "em",
    "strong",
    "i",
    "b",
    "u",
    "ul",
    "ol",
    "li",
    "blockquote",
    "code",
    "pre",
    "a",
    "h1",
    "h2",
    "h3",
    "h4",
}

ALLOWED_ATTRS = {
    "a": {"href", "title"},
}


def _safe_url(value: str) -> str | None:
    """Allow only http(s) and relative URLs.  Reject javascript: and data:."""
    candidate = value.strip()
    if not candidate:
        return None
    parsed = urlparse(candidate)
    if parsed.scheme in {"", "http", "https"}:
        return candidate
    return None


class _Sanitizer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in ALLOWED_TAGS:
            return
        allowed = ALLOWED_ATTRS.get(tag, set())
        kept: list[str] = []
        for name, value in attrs:
            if name not in allowed or value is None:
                continue
            if name == "href":
                safe = _safe_url(value)
                if safe is None:
                    continue
                kept.append(f'href="{safe}"')
                kept.append('rel="noopener noreferrer"')
                kept.append('target="_blank"')
            else:
                kept.append(f'{name}="{value}"')
        attr_str = (" " + " ".join(kept)) if kept else ""
        if tag == "br":
            self._out.append("<br>")
        else:
            self._out.append(f"<{tag}{attr_str}>")

    def handle_endtag(self, tag: str) -> None:
        if tag in ALLOWED_TAGS and tag != "br":
            self._out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        self._out.append(
            data.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )

    def result(self) -> str:
        return "".join(self._out)


def sanitize_html(raw: str | None) -> str:
    """Return a safe HTML fragment, or an empty string if there is nothing to show."""
    if not raw:
        return ""
    parser = _Sanitizer()
    parser.feed(unescape(raw))
    parser.close()
    return parser.result().strip()


def html_to_text(raw: str | None) -> str:
    """Flatten HTML to plain text for CLI output."""
    if not raw:
        return ""
    # Reuse the sanitizer, then strip remaining tags with a second pass.
    safe = sanitize_html(raw)

    class _Text(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.parts: list[str] = []

        def handle_data(self, data: str) -> None:
            self.parts.append(data)

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag in {"p", "br", "li"}:
                self.parts.append("\n")

    extractor = _Text()
    extractor.feed(safe)
    extractor.close()
    lines = [" ".join(line.split()) for line in "".join(extractor.parts).splitlines()]
    return "\n".join(line for line in lines if line).strip()
