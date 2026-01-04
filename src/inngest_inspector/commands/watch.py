"""Watch command for Inngest Inspector."""

import time
from typing import Annotated

import typer
from rich.live import Live
from rich.table import Table

from inngest_inspector.api.client import InngestAPIError, InngestClient
from inngest_inspector.api.types import InngestRun, RunStatus
from inngest_inspector.utils.config import get_config, validate_event_id, validate_run_id
from inngest_inspector.utils.display import (
    console,
    display_error,
    display_info,
    display_success,
    format_duration,
    format_status,
    format_timestamp,
)


def _is_terminal_status(status: RunStatus) -> bool:
    """Check if a status is terminal (run has finished)."""
    return status in (RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED)


def _build_run_table(run: InngestRun) -> Table:
    """Build a table showing run status."""
    table = Table(show_header=True, header_style="bold", title="Run Status")
    table.add_column("Field")
    table.add_column("Value")

    table.add_row("Run ID", run.run_id)
    table.add_row("Status", format_status(run.status))
    table.add_row("Function", run.function_name or run.function_id or "N/A")
    table.add_row("Started", format_timestamp(run.run_started_at))
    table.add_row("Duration", format_duration(run.run_started_at, run.ended_at))

    if run.ended_at:
        table.add_row("Ended", format_timestamp(run.ended_at))

    return table


def _build_runs_table(runs: list[InngestRun], event_id: str) -> Table:
    """Build a table showing multiple runs."""
    table = Table(
        show_header=True,
        header_style="bold",
        title=f"Runs for Event {event_id[:12]}...",
    )
    table.add_column("Run ID")
    table.add_column("Status")
    table.add_column("Function")
    table.add_column("Duration")

    for run in runs:
        table.add_row(
            run.run_id[-12:],
            format_status(run.status),
            run.function_name or run.function_id or "N/A",
            format_duration(run.run_started_at, run.ended_at),
        )

    return table


def watch(
    run: Annotated[
        str | None,
        typer.Option(
            "--run",
            "-r",
            help="Watch a specific run ID",
        ),
    ] = None,
    event: Annotated[
        str | None,
        typer.Option(
            "--event",
            "-e",
            help="Watch all runs for a specific event",
        ),
    ] = None,
    interval: Annotated[
        int,
        typer.Option(
            "--interval",
            "-i",
            help="Polling interval in seconds (1-300)",
            min=1,
            max=300,
        ),
    ] = 5,
    timeout: Annotated[
        int | None,
        typer.Option(
            "--timeout",
            "-t",
            help="Maximum watch duration in minutes (1-60)",
            min=1,
            max=60,
        ),
    ] = None,
) -> None:
    """Watch runs in real-time."""
    try:
        if not run and not event:
            raise typer.BadParameter("Either --run or --event must be specified")

        if run and event:
            raise typer.BadParameter("Cannot specify both --run and --event")

        config = get_config()
        start_time = time.time()
        timeout_seconds = timeout * 60 if timeout else None

        with InngestClient(config) as client:
            if run:
                if not validate_run_id(run):
                    raise typer.BadParameter(
                        f"Invalid run ID format: {run}\nRun IDs should be 26-character ULIDs."
                    )

                display_info(f"Watching run {run} (Ctrl+C to stop)...")

                with Live(console=console, refresh_per_second=1) as live:
                    while True:
                        try:
                            run_data = client.get_run(run)
                            live.update(_build_run_table(run_data))

                            if _is_terminal_status(run_data.status):
                                live.stop()
                                if run_data.status == RunStatus.COMPLETED:
                                    display_success("Run completed!")
                                elif run_data.status == RunStatus.FAILED:
                                    display_error("Run failed!")
                                else:
                                    display_info(f"Run ended with status: {run_data.status.value}")
                                break

                            # Check timeout
                            if timeout_seconds:
                                elapsed = time.time() - start_time
                                if elapsed >= timeout_seconds:
                                    live.stop()
                                    display_info("Watch timeout reached.")
                                    break

                            time.sleep(interval)

                        except KeyboardInterrupt:
                            live.stop()
                            display_info("Watch stopped.")
                            break

            elif event:
                if not validate_event_id(event):
                    raise typer.BadParameter(
                        f"Invalid event ID format: {event}\nEvent IDs should be 26-character ULIDs."
                    )

                display_info(f"Watching runs for event {event} (Ctrl+C to stop)...")

                with Live(console=console, refresh_per_second=1) as live:
                    while True:
                        try:
                            runs = client.get_event_runs(event)
                            live.update(_build_runs_table(runs, event))

                            # Check if all runs are in terminal state
                            all_terminal = (
                                all(_is_terminal_status(r.status) for r in runs) if runs else False
                            )

                            if all_terminal and runs:
                                live.stop()
                                display_success("All runs have completed!")
                                break

                            # Check timeout
                            if timeout_seconds:
                                elapsed = time.time() - start_time
                                if elapsed >= timeout_seconds:
                                    live.stop()
                                    display_info("Watch timeout reached.")
                                    break

                            time.sleep(interval)

                        except KeyboardInterrupt:
                            live.stop()
                            display_info("Watch stopped.")
                            break

    except ValueError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
    except InngestAPIError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
