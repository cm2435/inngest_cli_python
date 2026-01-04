"""List command for Inngest Inspector."""

from typing import Annotated

import typer

from inngest_inspector.api.client import InngestAPIError, InngestClient
from inngest_inspector.api.types import RunStatus
from inngest_inspector.utils.config import get_config
from inngest_inspector.utils.display import (
    console,
    display_error,
    display_info,
    display_runs_table,
    output_json,
)


def list_runs(
    status: Annotated[
        str | None,
        typer.Option(
            "--status",
            "-s",
            help="Filter by status: Running, Queued, Completed, Failed, Cancelled",
        ),
    ] = None,
    function: Annotated[
        str | None,
        typer.Option(
            "--function",
            "-f",
            help="Filter by function ID or name (supports partial matches)",
        ),
    ] = None,
    limit: Annotated[
        int,
        typer.Option(
            "--limit",
            "-l",
            help="Maximum number of results (1-100)",
            min=1,
            max=100,
        ),
    ] = 20,
    hours: Annotated[
        int | None,
        typer.Option(
            "--hours",
            help="Show runs from the last N hours",
            min=1,
        ),
    ] = None,
    after: Annotated[
        str | None,
        typer.Option(
            "--after",
            help="Show runs started after this timestamp (ISO 8601 format)",
        ),
    ] = None,
    before: Annotated[
        str | None,
        typer.Option(
            "--before",
            help="Show runs started before this timestamp (ISO 8601 format)",
        ),
    ] = None,
    format: Annotated[
        str,
        typer.Option(
            "--format",
            help="Output format: table or json",
        ),
    ] = "table",
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            "-v",
            help="Show detailed debug information",
        ),
    ] = False,
) -> None:
    """List runs with optional filtering."""
    try:
        # Validate status if provided
        if status:
            normalized_status = status.capitalize()
            valid_statuses = [s.value for s in RunStatus]
            if normalized_status not in valid_statuses:
                raise typer.BadParameter(
                    f"Invalid status '{status}'. Available: {', '.join(valid_statuses)}"
                )
            status = normalized_status

        config = get_config()
        is_json = format == "json"

        if not is_json:
            filter_info = []
            if status:
                filter_info.append(f"status: {status}")
            if function:
                filter_info.append(f"function: {function}")
            filter_str = f" with {', '.join(filter_info)}" if filter_info else ""
            display_info(f"Fetching runs{filter_str}...")

        with InngestClient(config, verbose=verbose) as client:
            response = client.list_runs(
                status=status,
                function_id=function,
                limit=limit,
                hours=hours,
                after=after,
                before=before,
            )

            if is_json:
                output_json(
                    {
                        "runs": [run.model_dump(mode="json") for run in response.data],
                        "total": len(response.data),
                        "has_more": response.has_more,
                    }
                )
            else:
                display_runs_table(response.data)
                display_info(f"Total: {len(response.data)} run(s)")

                if response.has_more:
                    console.print(
                        "[dim]More results available. Increase --limit to see more.[/dim]"
                    )

    except ValueError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
    except InngestAPIError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
