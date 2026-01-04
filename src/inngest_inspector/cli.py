"""CLI entry point for Inngest Inspector."""

import typer

from inngest_inspector import __version__
from inngest_inspector.commands.cancel import cancel
from inngest_inspector.commands.jobs import jobs
from inngest_inspector.commands.list import list_runs
from inngest_inspector.commands.status import status
from inngest_inspector.commands.watch import watch

app = typer.Typer(
    name="inngest-inspect",
    help="CLI for managing and debugging Inngest jobs - list, watch, cancel, filter by status.",
    no_args_is_help=True,
)


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        print(f"inngest-inspect version {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        "-V",
        help="Show version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
) -> None:
    """Inngest Inspector - CLI for managing and debugging Inngest jobs."""
    pass


# Register commands
app.command(name="list", help="List runs with optional filtering")(list_runs)
app.command(name="status", help="Get the status of runs")(status)
app.command(name="jobs", help="Show jobs/steps for a run")(jobs)
app.command(name="watch", help="Watch runs in real-time")(watch)
app.command(name="cancel", help="Cancel runs")(cancel)


if __name__ == "__main__":
    app()
