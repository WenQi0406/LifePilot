from dataclasses import dataclass
from uuid import UUID

from lifepilot.domain.errors import InvalidTitleError


def _validate_title(title: str) -> str:
    normalized_title = title.strip()
    if not normalized_title:
        raise InvalidTitleError("Title must not be empty")
    return normalized_title


@dataclass(init=False, eq=False)
class LifeObject:
    _id: UUID
    _user_id: UUID
    _title: str

    def __init__(self, *, id: UUID, user_id: UUID, title: str) -> None:
        normalized_title = _validate_title(title)
        self._id = id
        self._user_id = user_id
        self._title = normalized_title

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    def rename(self, new_title: str) -> None:
        normalized_title = _validate_title(new_title)
        self._title = normalized_title
