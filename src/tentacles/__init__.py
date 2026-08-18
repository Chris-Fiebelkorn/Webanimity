"""Tentacles: an extensible feed and subscription reader.

This package is organized so you can learn one idea at a time:

* ``models`` — the data we store (subscriptions and items)
* ``db`` — SQLite persistence
* ``sources`` — plugins that understand RSS, podcasts, YouTube, …
* ``service`` — the shared “brain” used by both the CLI and the web UI
* ``cli`` / ``web`` — two different faces for the same brain

Start with ``LEARNING.md`` in the project root if you are new to Python.
"""

__version__ = "0.1.0"
