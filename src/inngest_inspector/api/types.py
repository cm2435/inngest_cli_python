"""Pydantic models for Inngest API types."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RunStatus(str, Enum):
    """Status of an Inngest run."""

    RUNNING = "Running"
    QUEUED = "Queued"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


class InngestRun(BaseModel):
    """Represents an Inngest function run."""

    run_id: str = Field(..., min_length=1, description="Unique run identifier (ULID)")
    status: RunStatus = Field(..., description="Current status of the run")
    run_started_at: datetime = Field(..., description="When the run started")
    ended_at: datetime | None = Field(None, description="When the run ended (if completed)")
    output: Any | None = Field(None, description="Output data from the run")
    event_id: str | None = Field(None, description="ID of the triggering event")
    function_id: str | None = Field(None, description="ID of the function")
    function_name: str | None = Field(None, description="Name of the function")
    function_version: int | None = Field(None, ge=0, description="Version of the function")


class InngestJob(BaseModel):
    """Represents a job/step within an Inngest run."""

    id: str = Field(..., min_length=1, description="Unique job identifier")
    run_id: str = Field(..., min_length=1, description="Parent run ID")
    step: str = Field(..., min_length=1, description="Step name")
    status: RunStatus = Field(..., description="Current status of the job")
    started_at: datetime = Field(..., description="When the job started")
    ended_at: datetime | None = Field(None, description="When the job ended")
    output: Any | None = Field(None, description="Output data from the job")
    error: Any | None = Field(None, description="Error details if failed")


class InngestEvent(BaseModel):
    """Represents an Inngest event."""

    id: str = Field(..., min_length=1, description="Unique event identifier")
    name: str = Field(..., min_length=1, description="Event name")
    data: Any | None = Field(None, description="Event payload data")
    ts: int | None = Field(None, description="Event timestamp (unix ms)")
    user: Any | None = Field(None, description="User data")
    v: str | None = Field(None, description="Event version")


class ListRunsResponse(BaseModel):
    """Response from listing runs."""

    data: list[InngestRun]
    has_more: bool = False
    cursor: str | None = None


class EventRunsResponse(BaseModel):
    """Response from getting runs for an event."""

    data: list[InngestRun]


class JobsResponse(BaseModel):
    """Response from getting jobs for a run."""

    data: list[InngestJob]


class ApiConfig(BaseModel):
    """Configuration for the Inngest API client."""

    signing_key: str = Field(..., min_length=1, description="Inngest signing key")
    base_url: str = Field(
        default="https://api.inngest.com",
        description="Base URL for the Inngest API",
    )
    environment_slug: str | None = Field(
        None,
        description="Environment slug (e.g., 'production', 'branch/my-feature')",
    )
