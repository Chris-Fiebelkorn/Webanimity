# Learning Tentacles

This file is a guided tour. You do not need prior Python experience beyond “I can run commands in a terminal.” Read it top to bottom once, then keep it open while you click through the source.

## 1. What you will practice

- **Running a program** from the command line
- **Modules and packages** (files that import each other)
- **Data classes** (structured records)
- **A database** (SQLite: tables, rows, SQL)
- **HTTP** (downloading a feed)
- **Parsing XML** (RSS, Atom, OPML)
- **Object-oriented plugins** (one interface, several implementations)
- **Two user interfaces sharing one brain** (CLI + web)
- **Tests** (pytest: code that checks other code)

Each of those has a home in this repository. The table at the end of this file maps idea → file.

## 2. Install and poke it

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
tentacles demo
tentacles unread
tentacles serve
```

`python3 -m venv .venv` creates an isolated folder of packages so Tentacles does not fight with the rest of your system. `pip install -e ".[dev]"` installs this project in **editable** mode: you can change a `.py` file and run `tentacles` again without reinstalling.

The `demo` command loads three *fake* feeds from `src/tentacles/fixtures/` so you can explore without the internet.

## 3. Mental model

```
You  --subscribe-->  Subscription (a blog / show / channel)
                         |
                         |  refresh downloads XML
                         v
                       Item, Item, Item  (articles, episodes, videos)
```

A **source plugin** is the translator between “a URL on the internet” and “a `ParsedFeed` of entries.” RSS, podcast, and YouTube are three translators that all speak the same output language.

The **service** (`Tentacles` in `service.py`) is the only object the CLI and the website talk to. If you add a feature, add it there first. Then wire a command *and* a button to it.

## 4. A file-by-file walk

Open these in order. Read the module docstring at the top of each file before the code.

1. `src/tentacles/models.py` — the nouns: `Subscription`, `Item`, `ParsedFeed`.
2. `src/tentacles/db.py` — how those nouns become rows in SQLite. Look at `SCHEMA` and one `INSERT`.
3. `src/tentacles/fetch.py` — `FeedFetcher` is a **protocol**: anything with `.get(url)` counts. Tests pass a dictionary instead of the internet.
4. `src/tentacles/sources/base.py` — the plugin interface and the **registry**.
5. `src/tentacles/sources/rss.py` — where `feedparser` turns XML into our dataclasses.
6. `src/tentacles/sources/podcast.py` — almost the same, labeled `podcast` so the UI can show an `<audio>` player.
7. `src/tentacles/sources/youtube.py` — rewrites channel/`@handle` URLs into YouTube’s public Atom feed.
8. `src/tentacles/service.py` — subscribe, refresh, mark read. This is the heart.
9. `src/tentacles/cli.py` — `argparse` subcommands that print text.
10. `src/tentacles/web.py` — Flask routes that render HTML from `templates/`.
11. `src/tentacles/sanitize.py` — why feed HTML is untrusted (XSS) and how we allow-list tags.
12. `tests/test_service.py` — if you change behavior, change a test first or alongside it.

## 5. How a subscribe call actually runs

Typing `tentacles subscribe https://example.com/feed.xml` does this:

1. `cli.main` parses the words into `args`.
2. `open_app` opens (or creates) the SQLite file.
3. `Tentacles.subscribe` asks the **registry** which plugin should handle the URL.
4. The plugin may **rewrite** the URL (`prepare_url`). YouTube does this; RSS does not.
5. The **fetcher** downloads the document.
6. The plugin **parses** it into a `ParsedFeed`.
7. If the entries have audio files, the service relabels the feed as a podcast.
8. One row is inserted into `subscriptions`, then one row per new entry into `items`.
9. The CLI prints the title and how many items arrived.

The website’s “Add feed” form calls the same `subscribe` method. That is the point of `service.py`.

## 6. Tests are a second copy of the spec

```bash
pytest
```

`tests/conftest.py` builds a Tentacles app pointed at a **temporary** database and a `MappingFetcher` full of fixture XML. No test should need the network.

Patterns to notice:

- A test file is just functions named `test_…`.
- Arguments like `app` and `tmp_path` are fixtures pytest injects.
- `capsys` captures what the CLI printed.

Try breaking something on purpose: in `rss_sample.xml` change a `<title>`, run `pytest`, and watch `test_subscribe_rss_and_unread_count` fail. Then undo it. That loop — change, run tests, read the failure — is everyday programming.

## 7. Exercises

Do these in order. Each one is small enough to finish in one sitting.

1. **Cosmetic.** In `src/tentacles/static/style.css`, change `--accent` and refresh the browser. You just edited a user interface.
2. **A new CLI flag.** Add `--json` to `tentacles list` so it prints subscriptions as JSON (`json.dumps`). Look at how `list` is handled in `cli.py`.
3. **Mark all read from the inbox is already there.** Add the same action to the CLI if you want a second path: it already exists as `tentacles catchup`. Read that command and write a test for it in `tests/test_cli.py`.
4. **Search.** Add `Tentacles.search(query)` that uses `SELECT … WHERE title LIKE ?` in `db.py`, then a `tentacles search QUERY` command. Remember `?` placeholders — never glue the query into SQL with an f-string.
5. **A new source.** Follow `docs/adding-a-source.md` and add a `reddit` plugin that accepts `https://www.reddit.com/r/…` and fetches `…/.rss`.
6. **Unread filter in the web list.** On a subscription page, add a checkbox (or two links) for “unread only” by passing a query parameter to the Flask route.

If an exercise fights you, write a failing test first. The error message is usually a better tutor than guessing.

## 8. Glossary

| Word | Meaning here |
| --- | --- |
| RSS / Atom | XML formats for “here are my latest posts.” |
| Enclosure | A file attached to an RSS item — usually the `.mp3` of a podcast episode. |
| OPML | An XML list of feeds, used to move subscriptions between apps. |
| Plugin | A class that knows one kind of source and registers itself by name. |
| Fixture | Sample data used by tests (and by `tentacles demo`). |
| SQLite | A database in a single file. |
| Factory | A function that *builds* an object (like `create_app`) instead of using a global. |

## 9. Idea → file

| Idea | File |
| --- | --- |
| Dataclasses | `src/tentacles/models.py` |
| SQL / SQLite | `src/tentacles/db.py` |
| Protocols / fakes | `src/tentacles/fetch.py` |
| Abstract base class | `src/tentacles/sources/base.py` |
| XML parsing | `src/tentacles/sources/rss.py`, `src/tentacles/opml.py` |
| Regular expressions | `src/tentacles/sources/youtube.py` |
| Application service | `src/tentacles/service.py` |
| argparse | `src/tentacles/cli.py` |
| Flask + Jinja | `src/tentacles/web.py`, `src/tentacles/templates/` |
| HTML sanitizing | `src/tentacles/sanitize.py` |
| pytest | `tests/` |
