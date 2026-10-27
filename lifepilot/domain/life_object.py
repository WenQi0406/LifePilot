from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from lifepilot.domain.errors import (
    InvalidConfidenceError,
    InvalidLifeObjectStatusTransitionError,
    InvalidTitleError,
    InvalidVersionError,
)
from lifepilot.domain.object_source import ObjectSource
from lifepilot.domain.time_utils import normalize_utc_timestamp


class LifeObjectStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ARCHIVED = "archived"


class LifeObjectType(StrEnum):
    EVENT = "event"
    COMMITMENT = "commitment"
    GOAL = "goal"
    ROUTINE = "routine"


class Importance(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


def _validate_title(title: str) -> str:
    normalized_title = title.strip()
    if not normalized_title:
        raise InvalidTitleError("Title must not be empty")
    return normalized_title


def _validate_confidence(confidence: float | None) -> float | None:
    if confidence is None:
        return confidence

    if not 0 <= confidence <= 1:
        raise InvalidConfidenceError("Confidence must be between 0 and 1")
    return confidence


@dataclass(init=False, eq=False)
class LifeObject:
    _id: UUID
    _user_id: UUID
    _title: str
    _status: LifeObjectStatus
    _created_at: datetime
    _updated_at: datetime
    _version: int
    _description: str | None
    _importance: Importance | None
    _confidence: float | None
    _source: ObjectSource

    def __init__(
        self,
        *,
        object_id: UUID,
        user_id: UUID,
        title: str,
        created_at: datetime,
        description: str | None = None,
        importance: Importance | None = None,
        confidence: float | None = None,
        source: ObjectSource,
    ) -> None:
        normalized_title = _validate_title(title)
        normalized_time = normalize_utc_timestamp(created_at)

        self._id = object_id
        self._user_id = user_id
        self._title = normalized_title
        self._status = LifeObjectStatus.DRAFT
        self._created_at = normalized_time
        self._updated_at = normalized_time
        self._version = 1
        self._description = description
        self._importance = importance
        self._confidence = _validate_confidence(confidence)
        self._source = source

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

    @property
    def description(self) -> str | None:
        return self._description

    @property
    def importance(self) -> Importance | None:
        return self._importance

    @property
    def confidence(self) -> float | None:
        return self._confidence

    # 在对象通过接纳检查后，将它从草稿状态转为正式活动状态。
    def activate(self, *, updated_at: datetime) -> None:
        if self._status is not LifeObjectStatus.DRAFT:
            raise InvalidLifeObjectStatusTransitionError(
                f"Cannot transition LifeObject from {self._status.value} "
                f"to {LifeObjectStatus.ACTIVE.value}"
            )

        normalized_time = normalize_utc_timestamp(updated_at)

        self._status = LifeObjectStatus.ACTIVE
        self._updated_at = normalized_time

    # 记录 Repository 原子更新成功后得到的下一个持久化版本。
    def record_persisted_version(self, new_version: int) -> None:
        if new_version != self._version + 1:
            raise InvalidVersionError(
                "Persisted version must increment the current version by exactly one"
            )
        self._version = new_version

    @property
    def source(self) -> ObjectSource:
        return self._source

    def rename(self, new_title: str, *, updated_at: datetime) -> None:
        normalized_title = _validate_title(new_title)
        normalized_time = normalize_utc_timestamp(updated_at)

        self._title = normalized_title
        self._updated_at = normalized_time
