"""Jobs command for Inngest Inspector."""

from typing import Annotated

import typer

from inngest_inspector.api.client import InngestAPIError, InngestClient
from inngest_inspector.utils.config import get_config, validate_run_id
from inngest_inspector.utils.display import (
    display_error,
    display_info,
    display_jobs_table,
    output_json,
)


def jobs(
    run_id: Annotated[
        str,
        typer.Argument(
            help="The run ID to get jobs/steps for",
        ),
    ],
    format: Annotated[
        str,
        typer.Option(
            "--format",
            help="Output format: table or json",
        ),
    ] = "table",
) -> None:
    """Show jobs/steps for a run."""
    try:
        if not validate_run_id(run_id):
            raise typer.BadParameter(
                f"Invalid run ID format: {run_id}\nRun IDs should be 26-character ULIDs."
            )

        config = get_config()
        is_json = format == "json"

        if not is_json:
            display_info(f"Fetching jobs for run {run_id}...")

        with InngestClient(config) as client:
            jobs_list = client.get_jobs(run_id)

            if is_json:
                output_json(
                    {
                        "run_id": run_id,
                        "jobs": [job.model_dump(mode="json") for job in jobs_list],
                        "total": len(jobs_list),
                    }
                )
            else:
                display_jobs_table(jobs_list)
                display_info(f"Total: {len(jobs_list)} job(s)")

    except ValueError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
    except InngestAPIError as e:
        display_error(str(e))
        raise typer.Exit(1) from e
