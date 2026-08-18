# Tentacles

Tentacles is a small, extensible **feed reader**. It follows RSS blogs, podcasts, and YouTube channels, stores them in a local SQLite database, and lets you read them from the terminal or a browser.

It is written in **Python 3.11+** and documented as a learning project: every module explains *why it exists*, tests show how each piece behaves, and `LEARNING.md` is a guided tour of the code.

## Why Python?

The request was “Python or Ruby.” Tentacles uses Python because:

- The language is already on this machine, and `feedparser` is the usual way to read RSS/Atom.
- The same ideas (objects, plugins, a database, a CLI, a web UI) exist in Ruby; once you can read this codebase, a Rails or Sinatra version will feel familiar.
- Type hints and dataclasses make the data flow easier to follow while you are learning.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Load sample feeds (no internet required)
tentacles demo

# Terminal
tentacles list
tentacles unread
tentacles show 1

# Browser (http://127.0.0.1:5000/)
tentacles serve
```

Follow a real feed:

```bash
tentacles subscribe https://www.theverge.com/rss/index.xml
tentacles subscribe https://feeds.simplecast.com/54nAGcIl --type podcast
tentacles subscribe https://www.youtube.com/@veritasium
```

Run the tests:

```bash
pytest
```

## What it can do

- Subscribe to RSS/Atom, podcast RSS (with an audio player), and YouTube channels (via YouTube’s public Atom feed — no API key).
- Refresh feeds, mark items read/unread, star items, and catch up on a whole subscription.
- Import and export [OPML](https://en.wikipedia.org/wiki/OPML) so you can move lists between readers.
- Auto-detect source type, or force `--type rss|podcast|youtube`.
- Swap in a new source by adding one plugin class (see `docs/adding-a-source.md`).

## Project map

| Path | What to read it for |
| --- | --- |
| `LEARNING.md` | Start here if you are learning to program. |
| `docs/architecture.md` | How the pieces fit together. |
| `docs/adding-a-source.md` | Add YouTube-like sources of your own. |
| `src/tentacles/service.py` | The shared “brain” behind CLI and web. |
| `src/tentacles/sources/` | Plugins: RSS, podcast, YouTube. |
| `src/tentacles/cli.py` | Terminal commands. |
| `src/tentacles/web.py` | Local website (Flask). |
| `tests/` | Executable examples of expected behavior. |

## Data

By default Tentacles stores a SQLite file at `~/.tentacles/tentacles.db`. Override it with `--db path/to/file.db` or the `TENTACLES_DB` environment variable.

## Command cheat sheet

```
tentacles sources              # installed plugins
tentacles subscribe URL
tentacles list
tentacles refresh [id]
tentacles unread
tentacles items [subscription_id]
tentacles show ITEM_ID
tentacles read ITEM_ID
tentacles star ITEM_ID
tentacles catchup [subscription_id]
tentacles import-opml file.opml
tentacles export-opml -o backup.opml
tentacles demo
tentacles serve --port 5000
```
