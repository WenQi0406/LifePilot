from typing import Protocol
from uuid import UUID

from lifepilot.domain.life_object import LifeObject


class LifeObjectRepository(Protocol):
    def get(self, *, user_id: UUID, object_id: UUID) -> LifeObject | None: ...

    def add(self, life_object: LifeObject) -> None: ...

    def save(self, life_object: LifeObject, *, expected_version: int) -> None: ...
