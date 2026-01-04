"""Configuration loading for Inngest Inspector."""

import os
from dataclasses import dataclass
from enum import Enum


class InngestMode(str, Enum):
    """Operating mode for Inngest Inspector."""

    DEV = "dev"  # Local dev server (no auth required)
    PROD = "prod"  # Managed Inngest (signing key required)


# Default URLs for each mode
DEFAULT_DEV_URL = "http://localhost:8288"
DEFAULT_PROD_URL = "https://api.inngest.com"


@dataclass
class InngestConfig:
    """Configuration for Inngest API access."""

    base_url: str
    mode: InngestMode = InngestMode.DEV
    signing_key: str | None = None
    environment_slug: str | None = None

    @property
    def is_dev(self) -> bool:
        """Check if running in dev mode."""
        return self.mode == InngestMode.DEV


def get_config(
    mode: InngestMode | str | None = None,
    base_url: str | None = None,
) -> InngestConfig:
    """Load configuration from environment variables and/or arguments.

    Dev mode (local Inngest server):
        - No signing key required
        - Default URL: http://localhost:8288

    Prod mode (managed Inngest):
        - INNGEST_SIGNING_KEY required
        - Default URL: https://api.inngest.com

    Environment Variables:
        INNGEST_MODE: 'dev' or 'prod' (default: 'dev')
        INNGEST_API_URL: Base URL for Inngest API
        INNGEST_SIGNING_KEY: Signing key (required for prod mode)
        INNGEST_ENV: Environment slug (e.g., 'production')
        INNGEST_DEV_SERVER_URL: Alternative to INNGEST_API_URL for dev mode

    Args:
        mode: Override mode (dev/prod). Falls back to INNGEST_MODE env var.
        base_url: Override base URL. Falls back to INNGEST_API_URL env var.

    Returns:
        InngestConfig with the loaded configuration

    Raises:
        ValueError: If required configuration is missing
    """
    # Determine mode
    if mode is None:
        mode_str = os.environ.get("INNGEST_MODE", "dev").lower()
    elif isinstance(mode, str):
        mode_str = mode.lower()
    else:
        mode_str = mode.value

    if mode_str not in ("dev", "prod"):
        raise ValueError(f"Invalid INNGEST_MODE: '{mode_str}'. Must be 'dev' or 'prod'.")

    inngest_mode = InngestMode(mode_str)

    # Determine base URL
    if base_url:
        resolved_url = base_url
    elif os.environ.get("INNGEST_API_URL"):
        resolved_url = os.environ["INNGEST_API_URL"]
    elif inngest_mode == InngestMode.DEV:
        # For dev mode, also check INNGEST_DEV_SERVER_URL
        resolved_url = os.environ.get("INNGEST_DEV_SERVER_URL", DEFAULT_DEV_URL)
    else:
        resolved_url = DEFAULT_PROD_URL

    # Get signing key
    signing_key = os.environ.get("INNGEST_SIGNING_KEY")

    # Validate: signing key required for prod mode
    if inngest_mode == InngestMode.PROD and not signing_key:
        raise ValueError(
            "Missing INNGEST_SIGNING_KEY environment variable!\n\n"
            "In production mode, a signing key is required.\n\n"
            "To set it:\n"
            '   export INNGEST_SIGNING_KEY="your-signing-key-here"\n\n'
            "Get your signing key from:\n"
            "   https://app.inngest.com/env/production/manage/signing-key\n\n"
            "Or use dev mode for local development:\n"
            "   export INNGEST_MODE=dev\n"
            "   export INNGEST_API_URL=http://localhost:8288"
        )

    environment_slug = os.environ.get("INNGEST_ENV")

    return InngestConfig(
        base_url=resolved_url,
        mode=inngest_mode,
        signing_key=signing_key,
        environment_slug=environment_slug,
    )


def validate_run_id(run_id: str) -> bool:
    """Validate that a run ID is in ULID format (26 characters, Crockford base32).

    Args:
        run_id: The run ID to validate

    Returns:
        True if valid, False otherwise
    """
    import re

    return bool(re.match(r"^[0-9A-HJKMNP-TV-Z]{26}$", run_id))


def validate_event_id(event_id: str) -> bool:
    """Validate that an event ID is in ULID format.

    Args:
        event_id: The event ID to validate

    Returns:
        True if valid, False otherwise
    """
    return validate_run_id(event_id)  # Same format
