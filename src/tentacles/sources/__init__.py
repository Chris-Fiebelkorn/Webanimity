"""Import source plugins so they register themselves.

Python only runs a module's top-level code (including ``@registry.register``)
when that module is imported.  Importing the plugins here makes

    from tentacles.sources import registry

enough to have RSS, podcast, and YouTube available.
"""

from tentacles.sources.base import SourcePlugin, registry
from tentacles.sources import podcast as _podcast  # noqa: F401
from tentacles.sources import rss as _rss  # noqa: F401
from tentacles.sources import youtube as _youtube  # noqa: F401

__all__ = ["SourcePlugin", "registry"]
