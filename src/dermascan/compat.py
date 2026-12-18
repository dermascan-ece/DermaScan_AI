"""Small runtime compatibility shims for supported Python versions."""

from datetime import datetime, timezone

UTC = getattr(datetime, "UTC", timezone.utc)  # noqa: UP017
