"""HTTP client for the Inngest API."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from pydantic import ValidationError

from inngest_inspector.api.types import (
    EventRunsResponse,
    InngestEvent,
    InngestJob,
    InngestRun,
    JobsResponse,
    ListRunsResponse,
)
from inngest_inspector.utils.config import InngestConfig


class InngestAPIError(Exception):
    """Exception raised for Inngest API errors."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class InngestClient:
    """Client for interacting with the Inngest REST API."""

    def __init__(self, config: InngestConfig, verbose: bool = False):
        """Initialize the Inngest client.

        Args:
            config: Configuration for API access
            verbose: Whether to enable verbose/debug output
        """
        self.config = config
        self.verbose = verbose
        self._input_data_cache: dict[str, Any] = {}

        headers: dict[str, str] = {
            "Content-Type": "application/json",
        }

        # Only add Authorization header if signing key is present (prod mode)
        if config.signing_key:
            headers["Authorization"] = f"Bearer {config.signing_key}"

        if config.environment_slug:
            headers["X-Inngest-Env"] = config.environment_slug

        self._client = httpx.Client(
            base_url=config.base_url,
            headers=headers,
            timeout=30.0,
        )

    def __enter__(self) -> "InngestClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the HTTP client."""
        self._client.close()

    def _debug(self, message: str) -> None:
        """Print debug message if verbose mode is enabled."""
        if self.verbose:
            print(f"Debug: {message}")

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        """Handle API response, raising appropriate errors.

        Args:
            response: The HTTP response

        Returns:
            Parsed JSON response data

        Raises:
            InngestAPIError: If the request failed
        """
        if response.status_code == 404:
            raise InngestAPIError(
                f"API endpoint not found (404)\n\n"
                f"Endpoint: {response.url}\n\n"
                f"This could mean:\n"
                f"   - The API endpoint structure has changed\n"
                f"   - Your signing key doesn't have access to this resource\n"
                f"   - The run/event ID doesn't exist\n\n"
                f"API Documentation: https://api-docs.inngest.com/",
                status_code=404,
            )
        elif response.status_code == 401:
            raise InngestAPIError(
                "Authentication failed (401)\n\n"
                "Your INNGEST_SIGNING_KEY appears to be invalid or expired.\n\n"
                "To fix this:\n"
                "   1. Get a new signing key from: "
                "https://app.inngest.com/env/production/manage/signing-key\n"
                "   2. Update your environment variable:\n"
                '      export INNGEST_SIGNING_KEY="signkey-prod-..."',
                status_code=401,
            )
        elif response.status_code == 403:
            raise InngestAPIError(
                "Access forbidden (403)\n\n"
                "Your signing key doesn't have permission to access this resource.\n\n"
                "Check that your key has the required scopes for this operation.",
                status_code=403,
            )
        elif response.status_code >= 400:
            try:
                error_data = response.json()
                message = error_data.get("message") or error_data.get("error") or str(error_data)
            except Exception:
                message = f"HTTP {response.status_code}: {response.reason_phrase}"
            raise InngestAPIError(f"API Error: {message}", status_code=response.status_code)

        return response.json()

    def get_run(self, run_id: str) -> InngestRun:
        """Get details for a specific run.

        Args:
            run_id: The run ID (ULID format)

        Returns:
            InngestRun with the run details

        Raises:
            InngestAPIError: If the request failed
        """
        response = self._client.get(f"/v1/runs/{run_id}")
        data = self._handle_response(response)

        try:
            return InngestRun.model_validate(data.get("data", data))
        except ValidationError as e:
            raise InngestAPIError(f"Failed to parse run response: {e}") from e

    def get_jobs(self, run_id: str) -> list[InngestJob]:
        """Get jobs/steps for a specific run.

        Args:
            run_id: The run ID

        Returns:
            List of InngestJob objects

        Raises:
            InngestAPIError: If the request failed
        """
        response = self._client.get(f"/v1/runs/{run_id}/jobs")
        data = self._handle_response(response)

        try:
            jobs_response = JobsResponse.model_validate(data)
            return jobs_response.data
        except ValidationError as e:
            raise InngestAPIError(f"Failed to parse jobs response: {e}") from e

    def cancel_run(self, run_id: str) -> None:
        """Cancel a specific run.

        Args:
            run_id: The run ID to cancel

        Raises:
            InngestAPIError: If the request failed
        """
        response = self._client.delete(f"/v1/runs/{run_id}")
        if response.status_code >= 400:
            self._handle_response(response)

    def list_events(
        self,
        limit: int = 100,
        cursor: str | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """List events from the API.

        Args:
            limit: Maximum number of events to return
            cursor: Pagination cursor
            name: Filter by event name

        Returns:
            Raw API response with events data and metadata
        """
        params: dict[str, str] = {"limit": str(limit)}
        if cursor:
            params["cursor"] = cursor
        if name:
            params["name"] = name

        response = self._client.get("/v1/events", params=params)
        return self._handle_response(response)

    def get_event(self, event_id: str) -> InngestEvent | None:
        """Get a specific event.

        Args:
            event_id: The event ID

        Returns:
            InngestEvent or None if not found
        """
        try:
            response = self._client.get(f"/v1/events/{event_id}")
            data = self._handle_response(response)
            return InngestEvent.model_validate(data.get("data", data))
        except InngestAPIError:
            return None
        except ValidationError:
            return None

    def get_event_runs(self, event_id: str) -> list[InngestRun]:
        """Get all runs triggered by a specific event.

        Args:
            event_id: The event ID

        Returns:
            List of InngestRun objects
        """
        response = self._client.get(f"/v1/events/{event_id}/runs")
        data = self._handle_response(response)

        try:
            runs_response = EventRunsResponse.model_validate(data)
            return runs_response.data
        except ValidationError as e:
            raise InngestAPIError(f"Failed to parse event runs response: {e}") from e

    def list_runs(
        self,
        status: str | None = None,
        function_id: str | None = None,
        limit: int = 20,
        hours: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> ListRunsResponse:
        """List runs with optional filtering.

        This method discovers runs via the events API since Inngest's
        direct runs listing is limited.

        Args:
            status: Filter by status (Running, Completed, Failed, Cancelled)
            function_id: Filter by function ID or name
            limit: Maximum number of runs to return
            hours: Only include runs from the last N hours
            after: Only include runs after this timestamp (ISO 8601)
            before: Only include runs before this timestamp (ISO 8601)

        Returns:
            ListRunsResponse with runs and pagination info
        """
        # Build events query params
        event_limit = 100 if status else min(limit * 2, 100)
        params: dict[str, str] = {"limit": str(event_limit)}

        # Time filtering
        if after:
            params["received_after"] = after
        elif hours:
            hours_ago = datetime.now(UTC) - timedelta(hours=hours)
            params["received_after"] = hours_ago.isoformat()
        elif status:
            # For status filtering, search back further
            month_ago = datetime.now(UTC) - timedelta(days=30)
            params["received_after"] = month_ago.isoformat()

        if before:
            params["received_before"] = before

        # Fetch events
        self._debug(f"Fetching events with params: {params}")
        events_data = self.list_events(limit=event_limit)
        events = events_data.get("data", [])
        self._debug(f"Found {len(events)} events")

        # Extract runs from events and enrich them
        runs: list[InngestRun] = []
        seen_run_ids: set[str] = set()

        for event in events:
            run_id = self._extract_run_id(event)
            if not run_id or run_id in seen_run_ids:
                continue

            seen_run_ids.add(run_id)

            try:
                run = self.get_run(run_id)

                # Apply status filter
                if status and run.status.value != status:
                    continue

                # Apply function filter
                if function_id:
                    matches_id = run.function_id == function_id
                    matches_name = run.function_name and function_id in run.function_name
                    if not (matches_id or matches_name):
                        continue

                # Extract and cache input data
                input_data = self._extract_input_data(event)
                if input_data:
                    self._input_data_cache[run_id] = input_data

                # Try to get function name from event
                if not run.function_name:
                    event_data = event.get("data", {})
                    if isinstance(event_data, dict):
                        fn_id = event_data.get("function_id")
                        if fn_id:
                            run = run.model_copy(update={"function_name": fn_id})

                runs.append(run)

                if len(runs) >= limit:
                    break

            except InngestAPIError:
                # Skip runs we can't fetch
                continue

        return ListRunsResponse(
            data=runs[:limit],
            has_more=len(runs) > limit or len(events) >= event_limit,
        )

    def get_input_data_for_run(self, run_id: str) -> Any | None:
        """Get cached input data for a run.

        Args:
            run_id: The run ID

        Returns:
            Cached input data or None
        """
        return self._input_data_cache.get(run_id)

    def _extract_run_id(self, event: dict[str, Any]) -> str | None:
        """Extract run ID from an event.

        Args:
            event: The event data

        Returns:
            Run ID or None
        """
        data = event.get("data")
        if not isinstance(data, dict):
            return None
        run_id = data.get("run_id")
        return run_id if isinstance(run_id, str) else None

    def _extract_input_data(self, event: dict[str, Any]) -> Any | None:
        """Extract input data from an event.

        Args:
            event: The event data

        Returns:
            Input data or None
        """
        data = event.get("data")
        if not isinstance(data, dict):
            return None

        # Try to get event info
        event_info = data.get("event")
        if not event_info:
            events_list = data.get("events")
            if isinstance(events_list, list) and events_list:
                event_info = events_list[0]

        if isinstance(event_info, dict):
            return event_info.get("data")

        return None
