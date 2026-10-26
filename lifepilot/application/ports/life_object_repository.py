from typing import Protocol
from uuid import UUID

from lifepilot.domain.life_object import LifeObject


class LifeObjectRepository(Protocol):
    # 在指定用户的数据范围内读取一个 LifeObject。
    def get(self, *, user_id: UUID, object_id: UUID) -> LifeObject | None: ...

    # 将新对象加入当前事务，但不负责提交事务。
    def add(self, life_object: LifeObject) -> None: ...

    # 按调用方读取时的版本保存已有对象，用于后续并发检查。
    def save(self, life_object: LifeObject, *, expected_version: int) -> None: ...
