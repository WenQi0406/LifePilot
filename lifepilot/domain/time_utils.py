from datetime import UTC, datetime

from lifepilot.domain.errors import InvalidTimestampError


def normalize_utc_timestamp(timestamp: datetime) -> datetime:
    """Reject timezone-naive timestamps and normalize aware timestamps to UTC."""
    if timestamp.utcoffset() is None:
        raise InvalidTimestampError("Timestamp must include timezone information")
    return timestamp.astimezone(UTC)
