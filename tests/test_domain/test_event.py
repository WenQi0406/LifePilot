from datetime import UTC, date, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from lifepilot.domain.date_window import DateWindow
from lifepilot.domain.errors import (
    InvalidEventDateError,
    InvalidTimestampError,
    InvalidTitleError,
)
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObjectStatus, LifeObjectType
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 1, 8, 0, tzinfo=UTC)


@pytest.mark.parametrize("description", [None, "", "  请提前阅读文档。\n带上笔记。  "])
def test_description_is_preserved_as_provided(description: str | None) -> None:
    obj = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        description=description,
    )

    assert obj.description == description


def test_description_defaults_to_none() -> None:
    obj = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
    )

    assert obj.description is None


def test_description_is_read_only() -> None:
    obj = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        description="Original notes",
    )

    with pytest.raises(AttributeError):
        setattr(obj, "description", "Replacement notes")

    assert obj.description == "Original notes"


def test_rename_preserves_description() -> None:
    obj = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        description="Original notes",
    )

    obj.rename("Team meeting", updated_at=CREATED_AT + timedelta(hours=1))

    assert obj.title == "Team meeting"
    assert obj.description == "Original notes"


def make_event(
    *,
    precision: DatePrecision = DatePrecision.EXACT,
    start: datetime | None = None,
    end: datetime | None = None,
    window: DateWindow | None = None,
) -> Event:
    return Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=precision,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        start_time=start,
        end_time=end,
        date_window=window,
    )


def test_event_has_fixed_type_without_constructor_argument() -> None:
    event = make_event(precision=DatePrecision.UNKNOWN)

    assert event.type is LifeObjectType.EVENT
    assert event.type.value == "event"


def test_event_rename_preserves_type() -> None:
    event = make_event(start=CREATED_AT)

    event.rename("Team meeting", updated_at=CREATED_AT + timedelta(hours=1))

    assert event.title == "Team meeting"
    assert event.type is LifeObjectType.EVENT


def test_event_type_rejects_direct_assignment() -> None:
    event = make_event(precision=DatePrecision.UNKNOWN)

    with pytest.raises(AttributeError):
        setattr(event, "type", LifeObjectType.GOAL)

    assert event.type is LifeObjectType.EVENT


@pytest.mark.parametrize("duration", [timedelta(0), timedelta(hours=1)])
def test_exact_event_accepts_ordered_or_equal_times(duration: timedelta) -> None:
    event = make_event(start=CREATED_AT, end=CREATED_AT + duration)

    assert event.start_time == CREATED_AT
    assert event.end_time == CREATED_AT + duration
    assert event.date_window is None
    assert event.date_precision is DatePrecision.EXACT
    assert event.status is LifeObjectStatus.DRAFT
    assert event.version == 1


@pytest.mark.parametrize(("start", "end"), [(CREATED_AT, None), (None, CREATED_AT)])
def test_exact_event_preserves_missing_time(
    start: datetime | None, end: datetime | None
) -> None:
    event = make_event(start=start, end=end)

    assert event.start_time == start
    assert event.end_time == end


def test_exact_event_requires_at_least_one_time() -> None:
    with pytest.raises(InvalidEventDateError):
        make_event()


def test_exact_event_rejects_reversed_times() -> None:
    with pytest.raises(InvalidEventDateError):
        make_event(start=CREATED_AT, end=CREATED_AT - timedelta(seconds=1))


@pytest.mark.parametrize("end_hour", [15, 16, 17])
def test_exact_event_compares_instants_across_timezones(end_hour: int) -> None:
    # 10:00 at UTC+2 is 08:00 UTC; 15/16/17 at UTC+8 is 07/08/09 UTC.
    start = datetime(2026, 10, 1, 10, tzinfo=timezone(timedelta(hours=2)))
    end = datetime(2026, 10, 1, end_hour, tzinfo=timezone(timedelta(hours=8)))

    if end_hour == 15:
        with pytest.raises(InvalidEventDateError):
            make_event(start=start, end=end)
    else:
        event = make_event(start=start, end=end)
        assert event.start_time == CREATED_AT
        assert event.end_time == CREATED_AT + timedelta(hours=end_hour - 16)
        assert event.start_time is not None
        assert event.end_time is not None
        assert event.start_time.tzinfo is UTC
        assert event.end_time.tzinfo is UTC


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (datetime(2026, 10, 1, 8), None),
        (None, datetime(2026, 10, 1, 8)),
    ],
)
def test_exact_event_rejects_naive_start_or_end(
    start: datetime | None, end: datetime | None
) -> None:
    with pytest.raises(InvalidTimestampError):
        make_event(start=start, end=end)


def test_exact_event_rejects_date_window() -> None:
    with pytest.raises(InvalidEventDateError):
        make_event(
            start=CREATED_AT,
            window=DateWindow(date(2026, 10, 1), date(2026, 10, 2)),
        )


@pytest.mark.parametrize(
    "precision",
    [
        DatePrecision.DAY,
        DatePrecision.WEEK,
        DatePrecision.MONTH,
        DatePrecision.SEASON,
        DatePrecision.UNKNOWN,
    ],
)
@pytest.mark.parametrize(("start", "end"), [(CREATED_AT, None), (None, CREATED_AT)])
def test_non_exact_event_rejects_either_exact_time(
    precision: DatePrecision, start: datetime | None, end: datetime | None
) -> None:
    with pytest.raises(InvalidEventDateError):
        make_event(precision=precision, start=start, end=end)


def test_unknown_event_rejects_date_window() -> None:
    with pytest.raises(InvalidEventDateError):
        make_event(
            precision=DatePrecision.UNKNOWN,
            window=DateWindow(date(2026, 10, 1), date(2026, 11, 1)),
        )


@pytest.mark.parametrize(
    "precision",
    [DatePrecision.DAY, DatePrecision.WEEK, DatePrecision.MONTH, DatePrecision.SEASON],
)
def test_imprecise_event_can_preserve_missing_window(precision: DatePrecision) -> None:
    event = make_event(precision=precision)

    assert event.date_precision is precision
    assert event.date_window is None
    assert event.start_time is None
    assert event.end_time is None


@pytest.mark.parametrize(
    ("precision", "start_date", "end_date"),
    [
        (DatePrecision.DAY, date(2026, 10, 1), date(2026, 10, 2)),
        (DatePrecision.MONTH, date(2026, 12, 1), date(2027, 1, 1)),
    ],
)
def test_date_window_is_not_converted_into_occupancy_times(
    precision: DatePrecision, start_date: date, end_date: date
) -> None:
    window = DateWindow(start_date, end_date)
    event = make_event(precision=precision, window=window)

    assert event.date_window == window
    assert event.start_time is None
    assert event.end_time is None


def test_month_event_preserves_date_window_and_common_fields() -> None:
    object_id = uuid4()
    user_id = uuid4()
    window = DateWindow(date(2026, 11, 1), date(2026, 12, 1))
    local_time = datetime(2026, 10, 1, 16, 0, tzinfo=timezone(timedelta(hours=8)))

    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.MONTH,
        object_id=object_id,
        user_id=user_id,
        title="  Trip  ",
        created_at=local_time,
        date_window=window,
    )

    assert event.id == object_id
    assert event.user_id == user_id
    assert event.title == "Trip"
    assert event.status is LifeObjectStatus.DRAFT
    assert event.version == 1
    assert event.created_at == CREATED_AT
    assert event.updated_at == CREATED_AT
    assert event.created_at.tzinfo is UTC
    assert event.updated_at.tzinfo is UTC
    assert event.date_precision is DatePrecision.MONTH
    assert event.date_window == window


def test_unknown_event_does_not_invent_date_window() -> None:
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Trip",
        created_at=CREATED_AT,
    )

    assert event.date_precision is DatePrecision.UNKNOWN
    assert event.date_window is None


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_event_rejects_blank_title(title: str) -> None:
    with pytest.raises(InvalidTitleError):
        Event(
            source=ObjectSource(kind=SourceKind.USER_INPUT),
            date_precision=DatePrecision.UNKNOWN,
            object_id=uuid4(),
            user_id=uuid4(),
            title=title,
            created_at=CREATED_AT,
        )


def test_event_rejects_timestamp_without_timezone() -> None:
    with pytest.raises(InvalidTimestampError):
        Event(
            source=ObjectSource(kind=SourceKind.USER_INPUT),
            date_precision=DatePrecision.UNKNOWN,
            object_id=uuid4(),
            user_id=uuid4(),
            title="Trip",
            created_at=datetime(2026, 10, 1, 8, 0),
        )


@pytest.mark.parametrize(
    ("attribute", "replacement"),
    [
        ("date_precision", DatePrecision.UNKNOWN),
        ("date_window", None),
        ("start_time", CREATED_AT),
        ("end_time", CREATED_AT),
    ],
)
def test_event_date_properties_reject_direct_assignment(
    attribute: str, replacement: object
) -> None:
    window = DateWindow(date(2026, 11, 1), date(2026, 12, 1))
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.MONTH,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Trip",
        created_at=CREATED_AT,
        date_window=window,
    )

    with pytest.raises(AttributeError):
        setattr(event, attribute, replacement)

    assert event.date_precision is DatePrecision.MONTH
    assert event.date_window == window
    assert event.start_time is None
    assert event.end_time is None


def test_event_rename_preserves_date_information() -> None:
    window = DateWindow(date(2026, 11, 1), date(2026, 12, 1))
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.MONTH,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Trip",
        created_at=CREATED_AT,
        date_window=window,
    )
    updated_at = CREATED_AT + timedelta(hours=1)

    event.rename("  Family trip  ", updated_at=updated_at)

    assert event.title == "Family trip"
    assert event.updated_at == updated_at
    assert event.created_at == CREATED_AT
    assert event.date_precision is DatePrecision.MONTH
    assert event.date_window == window


def test_event_preserves_location_and_timezone_with_utc_time() -> None:
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.EXACT,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        start_time=datetime(2026, 10, 2, 10, tzinfo=timezone(timedelta(hours=8))),
        location="会议室 A",
        timezone="Asia/Shanghai",
    )

    assert event.location == "会议室 A"
    assert event.timezone == "Asia/Shanghai"
    assert event.start_time == datetime(2026, 10, 2, 2, tzinfo=UTC)
    assert event.start_time is not None
    assert event.start_time.tzinfo is UTC


def test_event_defaults_location_and_timezone_to_none() -> None:
    # An offset on the timestamp must not be used to guess a named timezone.
    event = make_event(
        start=datetime(2026, 10, 2, 10, tzinfo=timezone(timedelta(hours=8)))
    )

    assert event.location is None
    assert event.timezone is None


@pytest.mark.parametrize(
    ("location", "timezone_name"),
    [(None, None), ("会议室 A", None), (None, "Asia/Shanghai")],
)
def test_event_allows_independently_unknown_location_and_timezone(
    location: str | None, timezone_name: str | None
) -> None:
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        location=location,
        timezone=timezone_name,
    )

    assert event.location == location
    assert event.timezone == timezone_name


@pytest.mark.parametrize(
    ("attribute", "replacement"),
    [("location", "会议室 B"), ("timezone", "Europe/London")],
)
def test_event_location_and_timezone_are_read_only(
    attribute: str, replacement: str
) -> None:
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        location="会议室 A",
        timezone="Asia/Shanghai",
    )

    with pytest.raises(AttributeError):
        setattr(event, attribute, replacement)

    assert event.location == "会议室 A"
    assert event.timezone == "Asia/Shanghai"


def test_event_rename_preserves_location_and_timezone() -> None:
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
        location="会议室 A",
        timezone="Asia/Shanghai",
    )

    event.rename("Team meeting", updated_at=CREATED_AT + timedelta(hours=1))

    assert event.title == "Team meeting"
    assert event.location == "会议室 A"
    assert event.timezone == "Asia/Shanghai"


@pytest.mark.parametrize("naive_field", ["created_at", "start_time", "end_time"])
def test_named_timezone_does_not_replace_timestamp_timezone(naive_field: str) -> None:
    naive_time = CREATED_AT.replace(tzinfo=None)
    with pytest.raises(InvalidTimestampError):
        Event(
            source=ObjectSource(kind=SourceKind.USER_INPUT),
            date_precision=DatePrecision.EXACT,
            object_id=uuid4(),
            user_id=uuid4(),
            title="Meeting",
            created_at=naive_time if naive_field == "created_at" else CREATED_AT,
            start_time=naive_time if naive_field == "start_time" else CREATED_AT,
            end_time=naive_time if naive_field == "end_time" else CREATED_AT,
            timezone="Asia/Shanghai",
        )
