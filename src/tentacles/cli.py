"""Command-line interface for Tentacles.

``argparse`` is in the Python standard library.  We give ``main()`` an optional
``argv`` list so tests can call it like a function instead of spawning a
subprocess.

Try:

    tentacles --help
    tentacles subscribe https://example.com/feed.xml
    tentacles unread
    tentacles serve
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from tentacles import __version__
from tentacles.errors import TentaclesError
from tentacles.sanitize import html_to_text
from tentacles.service import open_app
from tentacles.sources import registry


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tentacles",
        description="Tentacles — subscribe to RSS, podcasts, and YouTube channels.",
        epilog="Tip: run `tentacles demo` then `tentacles serve` for a local playground.",
    )
    parser.add_argument("--db", help="Path to the SQLite database (or set TENTACLES_DB).")
    parser.add_argument("--version", action="version", version=f"Tentacles {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    subscribe = sub.add_parser("subscribe", help="Follow a feed URL.")
    subscribe.add_argument("url", help="RSS, podcast, or YouTube URL.")
    subscribe.add_argument(
        "--type",
        dest="source_type",
        default="auto",
        choices=["auto", *registry.names()],
        help="Force a source plugin. Default: auto-detect.",
    )

    sub.add_parser("list", help="Show subscriptions.")

    unsub = sub.add_parser("unsubscribe", help="Stop following a subscription.")
    unsub.add_argument("id", type=int, help="Subscription id from `tentacles list`.")

    refresh = sub.add_parser("refresh", help="Download new items.")
    refresh.add_argument("id", nargs="?", type=int, help="Optional subscription id.")

    unread = sub.add_parser("unread", help="Show unread items.")
    unread.add_argument("-n", "--limit", type=int, default=20)

    items = sub.add_parser("items", help="Show items, optionally for one subscription.")
    items.add_argument("id", nargs="?", type=int, help="Optional subscription id.")
    items.add_argument("-n", "--limit", type=int, default=20)
    items.add_argument("--starred", action="store_true")

    show = sub.add_parser("show", help="Print one item, including its summary.")
    show.add_argument("id", type=int, help="Item id.")

    read = sub.add_parser("read", help="Mark an item as read.")
    read.add_argument("id", type=int)

    unread_one = sub.add_parser("unread-item", help="Mark an item as unread.")
    unread_one.add_argument("id", type=int)

    star = sub.add_parser("star", help="Toggle the star on an item.")
    star.add_argument("id", type=int)

    catchup = sub.add_parser("catchup", help="Mark items as read.")
    catchup.add_argument("id", nargs="?", type=int, help="Optional subscription id.")

    opml_in = sub.add_parser("import-opml", help="Subscribe to every feed in an OPML file.")
    opml_in.add_argument("path")

    opml_out = sub.add_parser("export-opml", help="Write subscriptions as OPML.")
    opml_out.add_argument("-o", "--output", help="File to write (default: stdout).")

    sub.add_parser("demo", help="Load bundled sample feeds (no internet required).")

    serve = sub.add_parser("serve", help="Start the local web interface.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=5000)
    serve.add_argument("--debug", action="store_true")

    sources = sub.add_parser("sources", help="List installed source plugins.")
    sources.set_defaults()

    return parser


def _print_item_line(item) -> None:
    flag = "*" if item.is_starred else " "
    state = " " if item.is_read else "●"
    when = (item.published_at or "")[:10]
    source = item.subscription_title or ""
    print(f" {state}{flag} [{item.id:>4}] {when}  {item.title}")
    extra = source
    if item.is_audio:
        extra = f"{extra} · audio" if extra else "audio"
    elif item.source_type == "youtube":
        extra = f"{extra} · video" if extra else "video"
    if extra:
        print(f"         {extra}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        app = open_app(args.db)
        return _dispatch(app, args)
    except TentaclesError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _dispatch(app, args) -> int:
    command = args.command

    if command == "subscribe":
        sub, count = app.subscribe(args.url, source_type=args.source_type)
        print(f"Subscribed to {sub.title} [{sub.source_type}] (id {sub.id}, {count} items).")
        return 0

    if command == "list":
        subs = app.list_subscriptions()
        if not subs:
            print("No subscriptions yet. Try `tentacles demo` or `tentacles subscribe URL`.")
            return 0
        for sub in subs:
            print(
                f"[{sub.id:>3}] {sub.title}  ({sub.source_type}, {sub.unread_count} unread)\n"
                f"      {sub.url}"
            )
        return 0

    if command == "unsubscribe":
        sub = app.unsubscribe(args.id)
        print(f"Unsubscribed from {sub.title}.")
        return 0

    if command == "refresh":
        results = app.refresh(args.id)
        total = 0
        for sub, count in results:
            print(f"{sub.title}: {count} new")
            total += count
        print(f"{total} new item(s) across {len(results)} feed(s).")
        return 0

    if command == "unread":
        items = app.list_items(unread=True, limit=args.limit)
        if not items:
            print("All caught up.")
            return 0
        for item in items:
            _print_item_line(item)
        return 0

    if command == "items":
        items = app.list_items(
            subscription_id=args.id,
            starred=True if args.starred else None,
            limit=args.limit,
        )
        if not items:
            print("No items.")
            return 0
        for item in items:
            _print_item_line(item)
        return 0

    if command == "show":
        item = app.get_item(args.id)
        print(f"{item.title}")
        print(f"from {item.subscription_title}  id={item.id}")
        if item.url:
            print(item.url)
        if item.media_url:
            print(f"media: {item.media_url}")
        print()
        text = html_to_text(item.summary) or "(no summary)"
        print(text)
        return 0

    if command == "read":
        item = app.mark_read(args.id, True)
        print(f"Marked read: {item.title}")
        return 0

    if command == "unread-item":
        item = app.mark_read(args.id, False)
        print(f"Marked unread: {item.title}")
        return 0

    if command == "star":
        item = app.toggle_star(args.id)
        state = "starred" if item.is_starred else "unstarred"
        print(f"{state}: {item.title}")
        return 0

    if command == "catchup":
        n = app.mark_all_read(args.id)
        print(f"Marked {n} item(s) as read.")
        return 0

    if command == "import-opml":
        imported = app.import_opml(path=args.path)
        print(f"Imported {len(imported)} feed(s).")
        for sub, count in imported:
            print(f"  {sub.title}: {count} items")
        return 0

    if command == "export-opml":
        xml = app.export_opml()
        if args.output:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(xml)
            print(f"Wrote {args.output}")
        else:
            print(xml, end="" if xml.endswith("\n") else "\n")
        return 0

    if command == "demo":
        loaded = app.load_demo()
        if not loaded:
            print("Demo feeds were already installed.")
            return 0
        print("Loaded demo feeds:")
        for sub, count in loaded:
            print(f"  [{sub.id}] {sub.title} ({sub.source_type}, {count} items)")
        print("Next: tentacles unread   or   tentacles serve")
        return 0

    if command == "sources":
        for plugin in registry.all():
            print(f"{plugin.name:12} {plugin.label}")
        return 0

    if command == "serve":
        from tentacles.web import create_app

        flask_app = create_app(app)
        print(f"Tentacles is swimming at http://{args.host}:{args.port}/")
        flask_app.run(host=args.host, port=args.port, debug=args.debug)
        return 0

    raise TentaclesError(f"Unhandled command {command}")


if __name__ == "__main__":
    raise SystemExit(main())
