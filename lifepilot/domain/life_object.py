from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from lifepilot.domain.errors import InvalidTimestampError, InvalidTitleError


class LifeObjectStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ARCHIVED = "archived"


def _validate_title(title: str) -> str:
    normalized_title = title.strip()
    if not normalized_title:
        raise InvalidTitleError("Title must not be empty")
    return normalized_title


def _validate_timestamp(timestamp: datetime) -> datetime:
    if timestamp.utcoffset() is None:
        raise InvalidTimestampError("Timestamp must include timezone information")
    return timestamp.astimezone(UTC)


@dataclass(init=False, eq=False)
class LifeObject:
    _id: UUID
    _user_id: UUID
    _title: str
    _status: LifeObjectStatus
    _created_at: datetime
    _updated_at: datetime
    _version: int

    def __init__(
        self,
        *,
        object_id: UUID,
        user_id: UUID,
        title: str,
        created_at: datetime,
    ) -> None:
        normalized_title = _validate_title(title)
        normalized_time = _validate_timestamp(created_at)

        self._id = object_id
        self._user_id = user_id
        self._title = normalized_title
        self._status = LifeObjectStatus.DRAFT
        self._created_at = normalized_time
        self._updated_at = normalized_time
        self._version = 1

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def status(self) -> LifeObjectStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def version(self) -> int:
        return self._version

    def rename(self, new_title: str, *, updated_at: datetime) -> None:
        normalized_title = _validate_title(new_title)
        normalized_time = _validate_timestamp(updated_at)

        self._title = normalized_title
        self._updated_at = normalized_time
