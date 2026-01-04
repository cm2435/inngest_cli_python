"""Cancel command for Inngest Inspector."""

from typing import Annotated

import typer

from inngest_inspector.api.client import InngestAPIError, InngestClient
from inngest_inspector.utils.config import get_config, validate_run_id
from inngest_inspector.utils.display import (
    display_error,
    display_info,
    display_success,
    display_warning,
    output_json,
)


def cancel(
    run: Annotated[
        str | None,
        typer.Option(
            "--run",
            "-r",
            help="Cancel a specific run ID",
        ),
    ] = None,
    yes: Annotated[
        bool,
        typer.Option(
            "--yes",
            "-y",
            help="Skip confirmation prompt",
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Show what would be cancelled without actually cancelling",
        ),
    ] = False,
    format: Annotated[
        str,
        typer.Option(
            "--format",
            help="Output format: table or json",
        ),
    ] = "table",
) -> None:
    """Cancel runs."""
    try:
        if not run:
            raise typer.BadParameter("--run must be specified")

        if not validate_run_id(run):
            raise typer.BadParameter(
                f"Invalid run ID format: {run}\nRun IDs should be 26-character ULIDs."
            )

        config = get_config()
        is_json = format == "json"

        # Dry run mode
        if dry_run:
            if is_json:
                output_json({"action": "would_cancel", "run_id": run})
            else:
                display_info(f"Would cancel run: {run}")
            return

        # Confirmation
        if not yes:
            display_warning(f"Are you sure you want to cancel run {run}?")
            display_info("Use --yes to skip this confirmation")

            confirm = typer.confirm("Proceed with cancellation?")
            if not confirm:
                display_info("Cancellation aborted.")
                return

        # Perform cancellation
        with InngestClient(config) as client:
            client.cancel_run(run)

            if is_json:
                output_json({"action": "cancelled", "run_id": run})
            else:
                display_success(f"Cancelled run: {run}")

    except ValueError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
    except InngestAPIError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
