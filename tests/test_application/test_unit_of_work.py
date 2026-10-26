from types import TracebackType
from typing import Self
from uuid import UUID, uuid4

import pytest

from lifepilot.application.ports.life_object_repository import LifeObjectRepository
from lifepilot.application.ports.unit_of_work import UnitOfWork
from lifepilot.domain.life_object import LifeObject


class FakeLifeObjectRepository:
    # 测试替身不保存对象，因此读取结果固定为空。
    def get(self, *, user_id: UUID, object_id: UUID) -> LifeObject | None:
        return None

    # 提供与 Repository Port 相同的新增接口。
    def add(self, life_object: LifeObject) -> None:
        return None

    # 提供与 Repository Port 相同的更新接口。
    def save(self, life_object: LifeObject, *, expected_version: int) -> None:
        return None


class FakeUnitOfWork:
    # 初始化测试所需的 Repository、事务状态和锁记录。
    def __init__(self) -> None:
        self._life_objects = FakeLifeObjectRepository()
        self.committed = False
        self.rolled_back = False
        self.locked_user_ids: list[UUID] = []

    # 暴露参与当前工作单元的 Repository。
    @property
    def life_objects(self) -> LifeObjectRepository:
        return self._life_objects

    # 进入测试工作单元并返回自身。
    def __enter__(self) -> Self:
        return self

    # 未提交或发生异常时执行回滚，并让异常继续向外传播。
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is not None or not self.committed:
            self.rollback()

    # 记录工作单元已经显式提交。
    def commit(self) -> None:
        self.committed = True

    # 记录工作单元已经执行回滚。
    def rollback(self) -> None:
        self.rolled_back = True

    # 记录当前事务请求锁定的用户。
    def acquire_schedule_lock(self, *, user_id: UUID) -> None:
        self.locked_user_ids.append(user_id)


# 验证 Fake 的完整方法形状可替代 UnitOfWork Protocol。
def test_fake_unit_of_work_matches_application_port() -> None:
    fake = FakeUnitOfWork()
    unit_of_work: UnitOfWork = fake
    user_id = uuid4()

    with unit_of_work as current:
        current.acquire_schedule_lock(user_id=user_id)
        current.commit()

    assert current is fake
    assert current.life_objects is fake.life_objects
    assert fake.committed is True
    assert fake.rolled_back is False
    assert fake.locked_user_ids == [user_id]


# 验证正常退出但没有显式提交时也会回滚。
def test_fake_unit_of_work_rolls_back_when_not_committed() -> None:
    fake = FakeUnitOfWork()

    with fake:
        pass

    assert fake.committed is False
    assert fake.rolled_back is True


# 验证异常退出会回滚，同时不会吞掉原始异常。
def test_fake_unit_of_work_rolls_back_and_propagates_exception() -> None:
    fake = FakeUnitOfWork()

    with pytest.raises(RuntimeError, match="operation failed"):
        with fake:
            raise RuntimeError("operation failed")

    assert fake.committed is False
    assert fake.rolled_back is True
