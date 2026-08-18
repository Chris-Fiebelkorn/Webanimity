"""Application-specific errors.

Using a custom exception type lets the CLI and web UI catch *our* problems
(bad URL, unknown subscription) without accidentally swallowing bugs like
``TypeError``.
"""


class TentaclesError(Exception):
    """A user-facing error with a clear message."""


class FetchError(TentaclesError):
    """The feed document could not be downloaded."""


class ParseError(TentaclesError):
    """The feed document could not be understood."""


class NotFoundError(TentaclesError):
    """The requested subscription or item does not exist."""
