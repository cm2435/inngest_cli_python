"""Status command for Inngest Inspector."""

from typing import Annotated

import typer

from inngest_inspector.api.client import InngestAPIError, InngestClient
from inngest_inspector.utils.config import get_config, validate_event_id, validate_run_id
from inngest_inspector.utils.display import (
    display_error,
    display_run_details,
    display_runs_table,
    output_json,
)


def status(
    run: Annotated[
        str | None,
        typer.Option(
            "--run",
            "-r",
            help="Get status for a specific run ID (full ULID)",
        ),
    ] = None,
    event: Annotated[
        str | None,
        typer.Option(
            "--event",
            "-e",
            help="Get status for all runs of a specific event",
        ),
    ] = None,
    format: Annotated[
        str,
        typer.Option(
            "--format",
            help="Output format: table or json",
        ),
    ] = "table",
) -> None:
    """Get the status of runs."""
    try:
        if not run and not event:
            raise typer.BadParameter("Either --run or --event must be specified")

        if run and event:
            raise typer.BadParameter("Cannot specify both --run and --event")

        config = get_config()
        is_json = format == "json"

        with InngestClient(config) as client:
            if run:
                if not validate_run_id(run):
                    raise typer.BadParameter(
                        f"Invalid run ID format: {run}\nRun IDs should be 26-character ULIDs."
                    )

                run_data = client.get_run(run)
                input_data = client.get_input_data_for_run(run)

                # Try to fetch input data from event if not cached
                if not input_data and run_data.event_id:
                    event_data = client.get_event(run_data.event_id)
                    if event_data:
                        input_data = event_data.data

                if is_json:
                    output = run_data.model_dump(mode="json")
                    output["input_data"] = input_data
                    output_json(output)
                else:
                    display_run_details(run_data, input_data)

            elif event:
                if not validate_event_id(event):
                    raise typer.BadParameter(
                        f"Invalid event ID format: {event}\nEvent IDs should be 26-character ULIDs."
                    )

                runs = client.get_event_runs(event)

                if is_json:
                    output_json(
                        {
                            "event_id": event,
                            "runs": [r.model_dump(mode="json") for r in runs],
                            "total": len(runs),
                        }
                    )
                else:
                    display_runs_table(runs)

    except ValueError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
    except InngestAPIError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
