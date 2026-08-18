"""OPML import and export.

OPML (Outline Processor Markup Language) is the usual way feed readers share
subscription lists.  The file is XML that looks like:

    <outline type="rss" text="Example" xmlUrl="https://example.com/feed.xml"/>

We use the standard-library ``xml.etree.ElementTree`` so you can see every
step.  Never parse untrusted XML with ``xml.etree`` in a high-security
service (it is not a fully hardened parser), but it is the right teaching
tool for a local app.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from tentacles.errors import ParseError


def parse_opml(content: str) -> list[dict[str, str]]:
    """Return a list of ``{url, title, source_type}`` dicts from OPML text."""
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ParseError(f"Invalid OPML: {exc}") from exc

    feeds: list[dict[str, str]] = []
    for outline in root.iter("outline"):
        url = outline.attrib.get("xmlUrl") or outline.attrib.get("xmlurl")
        if not url:
            continue
        title = outline.attrib.get("title") or outline.attrib.get("text") or url
        source_type = "rss"
        outline_type = (outline.attrib.get("type") or "").lower()
        if outline_type in {"rss", "atom"}:
            source_type = "rss"
        feeds.append({"url": url, "title": title, "source_type": source_type})
    return feeds


def parse_opml_file(path: str | Path) -> list[dict[str, str]]:
    return parse_opml(Path(path).read_text(encoding="utf-8"))


def build_opml(feeds: list[dict[str, str]], title: str = "Tentacles subscriptions") -> str:
    """Serialize subscriptions to OPML 2.0 text."""
    opml = ET.Element("opml", version="2.0")
    head = ET.SubElement(opml, "head")
    ET.SubElement(head, "title").text = title
    body = ET.SubElement(opml, "body")
    for feed in feeds:
        attrib = {
            "type": "rss",
            "text": feed.get("title") or feed["url"],
            "title": feed.get("title") or feed["url"],
            "xmlUrl": feed["url"],
        }
        if feed.get("site_url"):
            attrib["htmlUrl"] = feed["site_url"]
        ET.SubElement(body, "outline", attrib)
    tree = ET.ElementTree(opml)
    ET.indent(tree, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(opml, encoding="unicode")
