import io

from rich.console import Console


def make_capturing_console(*, width: int = 100) -> tuple[Console, io.StringIO]:
    """A Rich Console pinned to a fixed width with color off, for approval tests.

    Table reflow (terminal width) and ANSI color codes (TTY detection) are both
    environment-dependent under CliRunner; approval tests need neither to vary
    between machines or CI.
    """
    buffer = io.StringIO()
    console = Console(file=buffer, width=width, no_color=True, highlight=False)
    return console, buffer
