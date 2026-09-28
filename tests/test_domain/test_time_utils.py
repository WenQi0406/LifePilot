from datetime import UTC, datetime, timedelta, timezone, tzinfo

import pytest

from lifepilot.domain.errors import InvalidTimestampError
from lifepilot.domain.time_utils import normalize_utc_timestamp


class MissingOffsetTimezone(tzinfo):
    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None


@pytest.mark.parametrize(
    "timestamp",
    [
        datetime(2026, 10, 1, 8),
        datetime(2026, 10, 1, 8, tzinfo=MissingOffsetTimezone()),
    ],
    ids=["no_tzinfo", "tzinfo_without_offset"],
)
def test_rejects_timestamp_without_effective_timezone(timestamp: datetime) -> None:
    with pytest.raises(InvalidTimestampError, match="timezone"):
        normalize_utc_timestamp(timestamp)


def test_preserves_utc_timestamp_and_precision() -> None:
    timestamp = datetime(2026, 10, 1, 8, 30, 15, 123456, tzinfo=UTC)
    result = normalize_utc_timestamp(timestamp)
    assert result == timestamp
    assert result.microsecond == 123456
    assert result.tzinfo is UTC


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        (
            datetime(2027, 1, 1, 1, tzinfo=timezone(timedelta(hours=8))),
            datetime(2026, 12, 31, 17, tzinfo=UTC),
        ),
        (
            datetime(2026, 12, 31, 23, tzinfo=timezone(timedelta(hours=-5))),
            datetime(2027, 1, 1, 4, tzinfo=UTC),
        ),
    ],
    ids=["positive_offset_previous_year", "negative_offset_next_year"],
)
def test_normalizes_across_date_boundaries(
    timestamp: datetime, expected: datetime
) -> None:
    original_offset = timestamp.utcoffset()
    result = normalize_utc_timestamp(timestamp)
    assert result == expected
    assert result.tzinfo is UTC
    assert result == timestamp
    assert timestamp.utcoffset() == original_offset
    assert normalize_utc_timestamp(result) == result
