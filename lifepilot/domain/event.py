from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from lifepilot.domain.date_window import DateWindow
from lifepilot.domain.errors import InvalidEventDateError, InvalidTimestampError
from lifepilot.domain.life_object import Importance, LifeObject, LifeObjectType


class DatePrecision(StrEnum):
    EXACT = "exact"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    SEASON = "season"
    UNKNOWN = "unknown"


def _validate_timestamp(timestamp: datetime) -> datetime:
    if timestamp.utcoffset() is None:
        raise InvalidTimestampError("Timestamp must include timezone information")
    return timestamp.astimezone(UTC)


@dataclass(init=False, eq=False)
class Event(LifeObject):
    _date_precision: DatePrecision
    _date_window: DateWindow | None
    _start_time: datetime | None
    _end_time: datetime | None
    _location: str | None
    _timezone: str | None

    def __init__(
        self,
        date_precision: DatePrecision,
        *,
        object_id: UUID,
        user_id: UUID,
        title: str,
        created_at: datetime,
        date_window: DateWindow | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        location: str | None = None,
        timezone: str | None = None,
        description: str | None = None,
        importance: Importance | None = None,
        confidence: float | None = None,
    ) -> None:
        super().__init__(
            object_id=object_id,
            user_id=user_id,
            title=title,
            created_at=created_at,
            description=description,
            importance=importance,
            confidence=confidence,
        )
        # 先检查时区并统一为 UTC，缺失的时间保持 None。
        normalized_start_time = (
            _validate_timestamp(start_time) if start_time is not None else None
        )
        normalized_end_time = (
            _validate_timestamp(end_time) if end_time is not None else None
        )

        # 准确时间与模糊日期范围使用不同的表示方式。
        if date_precision == DatePrecision.EXACT:
            if normalized_start_time is None and normalized_end_time is None:
                raise InvalidEventDateError(
                    "Exact precision requires a start time or an end time"
                )
            if date_window is not None:
                raise InvalidEventDateError(
                    "Exact precision must not include a date window"
                )
        else:
            if normalized_start_time is not None or normalized_end_time is not None:
                raise InvalidEventDateError(
                    "Non-exact precision must not include exact times"
                )
            if date_precision == DatePrecision.UNKNOWN and date_window is not None:
                raise InvalidEventDateError(
                    "Unknown precision must not include a date window"
                )

        # 两个时间都有值时才比较；相等允许通过。
        if (
            normalized_start_time is not None
            and normalized_end_time is not None
            and normalized_end_time < normalized_start_time
        ):
            raise InvalidEventDateError("End time must not be before start time")

        self._date_precision = date_precision
        self._date_window = date_window
        self._start_time = normalized_start_time
        self._end_time = normalized_end_time
        self._location = location
        self._timezone = timezone

    @property
    def date_precision(self) -> DatePrecision:
        return self._date_precision

    @property
    def date_window(self) -> DateWindow | None:
        return self._date_window

    @property
    def start_time(self) -> datetime | None:
        return self._start_time

    @property
    def end_time(self) -> datetime | None:
        return self._end_time

    @property
    def location(self) -> str | None:
        return self._location

    @property
    def timezone(self) -> str | None:
        return self._timezone

    @property
    def type(self) -> LifeObjectType:
        return LifeObjectType.EVENT
