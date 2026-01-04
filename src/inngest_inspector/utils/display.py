"""Display utilities for Inngest Inspector using Rich."""

from datetime import datetime
from typing import Any

from rich.console import Console
from rich.table import Table
from rich.text import Text

from inngest_inspector.api.types import InngestJob, InngestRun, RunStatus

console = Console()
error_console = Console(stderr=True)


def format_status(status: RunStatus | str) -> Text:
    """Format a run status with color and indicator.

    Args:
        status: The status to format

    Returns:
        Rich Text object with colored status
    """
    status_str = status.value if isinstance(status, RunStatus) else status
    status_lower = status_str.lower()

    if status_lower == "queued":
        return Text(f"● {status_str}", style="cyan")
    elif status_lower == "running":
        return Text(f"● {status_str}", style="yellow")
    elif status_lower == "completed":
        return Text(f"● {status_str}", style="green")
    elif status_lower == "failed":
        return Text(f"● {status_str}", style="red")
    elif status_lower == "cancelled":
        return Text(f"● {status_str}", style="dim")
    else:
        return Text(f"● {status_str}")


def format_duration(start_time: datetime, end_time: datetime | None = None) -> str:
    """Format duration between two times in human-readable format.

    Args:
        start_time: The start time
        end_time: The end time (defaults to now if None)

    Returns:
        Human-readable duration string (e.g., "5.2s", "2.1m", "1.5h")
    """
    end = end_time or datetime.now(start_time.tzinfo)
    duration_ms = (end - start_time).total_seconds() * 1000

    if duration_ms < 1000:
        return f"{int(duration_ms)}ms"
    elif duration_ms < 60000:
        return f"{duration_ms / 1000:.1f}s"
    elif duration_ms < 3600000:
        return f"{duration_ms / 60000:.1f}m"
    else:
        return f"{duration_ms / 3600000:.1f}h"


def format_timestamp(timestamp: datetime) -> str:
    """Format a timestamp for display.

    Args:
        timestamp: The timestamp to format

    Returns:
        Formatted timestamp string
    """
    return timestamp.strftime("%Y-%m-%d %H:%M:%S")


def display_runs_table(runs: list[InngestRun]) -> None:
    """Display a list of runs in a formatted table.

    Args:
        runs: List of runs to display
    """
    if not runs:
        console.print("[yellow]No runs found[/yellow]")
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("Run ID")
    table.add_column("Status")
    table.add_column("Function")
    table.add_column("Started")
    table.add_column("Duration")

    for run in runs:
        table.add_row(
            run.run_id,
            format_status(run.status),
            run.function_name or run.function_id or "N/A",
            format_timestamp(run.run_started_at),
            format_duration(run.run_started_at, run.ended_at),
        )

    console.print(table)


def display_run_details(run: InngestRun, input_data: Any | None = None) -> None:
    """Display detailed information about a run.

    Args:
        run: The run to display
        input_data: Optional input data for the run
    """
    is_failed = run.status == RunStatus.FAILED
    icon = "❌" if is_failed else "📋"

    console.print(f"\n[bold]{icon} Run Details[/bold]")
    console.print("─" * 50)
    console.print(f"[bold]ID:[/bold] {run.run_id}")
    console.print("[bold]Status:[/bold] ", end="")
    console.print(format_status(run.status))
    console.print(f"[bold]Function:[/bold] {run.function_name or run.function_id or 'N/A'}")

    if run.function_version is not None:
        console.print(f"[bold]Version:[/bold] {run.function_version}")

    console.print(f"[bold]Event ID:[/bold] {run.event_id or 'N/A'}")
    console.print(f"[bold]Started:[/bold] {format_timestamp(run.run_started_at)}")

    if run.ended_at:
        console.print(f"[bold]Ended:[/bold] {format_timestamp(run.ended_at)}")
        console.print(f"[bold]Duration:[/bold] {format_duration(run.run_started_at, run.ended_at)}")
    else:
        console.print(f"[bold]Duration:[/bold] {format_duration(run.run_started_at)} (running)")

    if input_data:
        console.print("\n[bold]Input Data:[/bold]")
        import json

        try:
            formatted = json.dumps(input_data, indent=2)
            console.print(f"[cyan]{formatted}[/cyan]")  # noqa: F541
        except (TypeError, ValueError):
            console.print(str(input_data))

    if run.output:
        output_label = "Error Details:" if is_failed else "Output:"
        console.print(f"\n[bold]{output_label}[/bold]")
        import json

        try:
            formatted = json.dumps(run.output, indent=2)
            if is_failed:
                console.print(f"[red]{formatted}[/red]")
            else:
                console.print(formatted)
        except (TypeError, ValueError):
            console.print(str(run.output))


def display_jobs_table(jobs: list[InngestJob]) -> None:
    """Display a list of jobs/steps in a formatted table.

    Args:
        jobs: List of jobs to display
    """
    if not jobs:
        console.print("[yellow]No jobs found[/yellow]")
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("Job ID")
    table.add_column("Step")
    table.add_column("Status")
    table.add_column("Started")
    table.add_column("Duration")

    for job in jobs:
        table.add_row(
            job.id[-12:],  # Show last 12 chars for brevity
            job.step,
            format_status(job.status),
            format_timestamp(job.started_at),
            format_duration(job.started_at, job.ended_at),
        )

    console.print(table)


def display_error(message: str) -> None:
    """Display an error message.

    Args:
        message: The error message to display
    """
    error_console.print(f"[red]❌ Error:[/red] {message}")


def display_success(message: str) -> None:
    """Display a success message.

    Args:
        message: The success message to display
    """
    console.print(f"[green]✅[/green] {message}")


def display_info(message: str) -> None:
    """Display an info message.

    Args:
        message: The info message to display
    """
    console.print(f"[blue]ℹ[/blue] {message}")


def display_warning(message: str) -> None:
    """Display a warning message.

    Args:
        message: The warning message to display
    """
    console.print(f"[yellow]⚠[/yellow] {message}")


def output_json(data: Any) -> None:
    """Output data as formatted JSON.

    Args:
        data: The data to output as JSON
    """
    import json

    console.print(json.dumps(data, indent=2, default=str))
