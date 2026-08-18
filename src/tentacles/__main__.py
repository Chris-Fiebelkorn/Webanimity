"""Allow ``python -m tentacles`` to launch the command-line interface."""

from tentacles.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
