from types import TracebackType
from typing import Protocol, Self
from uuid import UUID

from lifepilot.application.ports.life_object_repository import LifeObjectRepository


class UnitOfWork(Protocol):
    # 提供参与当前事务的 LifeObject Repository。
    @property
    def life_objects(self) -> LifeObjectRepository: ...

    # 进入工作单元边界，并返回当前工作单元。
    def __enter__(self) -> Self: ...

    # 退出时由具体实现回滚未提交事务并释放相关资源。
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    # 显式提交当前工作单元内的全部数据库变更。
    def commit(self) -> None: ...

    # 显式回滚当前工作单元内尚未提交的数据库变更。
    def rollback(self) -> None: ...

    # 为当前用户取得事务级排期锁，防止并发排期互相覆盖。
    def acquire_schedule_lock(self, *, user_id: UUID) -> None: ...
