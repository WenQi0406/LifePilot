from datetime import UTC, datetime
from types import TracebackType
from typing import Self
from uuid import UUID

import pytest

from lifepilot.application.alpha0_event_processing import (
    Alpha0EventProcessingOutcome,
    Alpha0EventProcessingResult,
)
from lifepilot.application.errors import (
    ObjectAlreadyExistsError,
    StorageUnavailableError,
)
from lifepilot.application.event_persistence import persist_activated_alpha0_event
from lifepilot.application.ports.life_object_repository import LifeObjectRepository
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObject, LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
EVENT_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
MATCHED_EVENT_ID = UUID("1cd7d0ab-b177-42f7-b84d-f13e4874371a")
CREATED_AT = datetime(2026, 11, 12, 9, 0, tzinfo=UTC)
ACTIVATED_AT = datetime(2026, 11, 12, 9, 5, tzinfo=UTC)


class RecordingLifeObjectRepository:
    # 记录当前事务中的待新增对象，并可模拟重复 ID 错误。
    def __init__(self, *, fail_add: bool = False) -> None:
        self.fail_add = fail_add
        self.pending_additions: list[LifeObject] = []

    def get(self, *, user_id: UUID, object_id: UUID) -> LifeObject | None:
        return None

    def add(self, life_object: LifeObject) -> None:
        if self.fail_add:
            raise ObjectAlreadyExistsError(object_id=life_object.id)
        self.pending_additions.append(life_object)

    def save(self, life_object: LifeObject, *, expected_version: int) -> None:
        raise AssertionError("New Event persistence must not call save")


class RecordingUnitOfWork:
    # 模拟工作单元的提交和回滚边界，不冒充真实数据库事务实现。
    def __init__(
        self,
        *,
        fail_add: bool = False,
        fail_commit: bool = False,
    ) -> None:
        self._life_objects = RecordingLifeObjectRepository(fail_add=fail_add)
        self.fail_commit = fail_commit
        self.enter_calls = 0
        self.commit_calls = 0
        self.rollback_calls = 0
        self.committed_objects: list[LifeObject] = []
        self.committed = False

    @property
    def life_objects(self) -> LifeObjectRepository:
        return self._life_objects

    def __enter__(self) -> Self:
        self.enter_calls += 1
        return self

    # 异常或未提交退出时清理待新增对象，并让原异常继续传播。
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is not None or not self.committed:
            self.rollback()

    def commit(self) -> None:
        self.commit_calls += 1
        if self.fail_commit:
            raise StorageUnavailableError

        self.committed_objects.extend(self._life_objects.pending_additions)
        self._life_objects.pending_additions.clear()
        self.committed = True

    def rollback(self) -> None:
        self.rollback_calls += 1
        self._life_objects.pending_additions.clear()

    def acquire_schedule_lock(self, *, user_id: UUID) -> None:
        raise AssertionError("Unknown-date Alpha 0 persistence must not lock schedules")


# 构造接纳通过并已由领域状态机激活、但尚未持久化的 Event 结果。
def make_activated_result() -> Alpha0EventProcessingResult:
    event = make_draft_event()
    event.activate(updated_at=ACTIVATED_AT)
    return Alpha0EventProcessingResult(
        outcome=Alpha0EventProcessingOutcome.ACTIVATED,
        reason="Event passed Alpha 0 processing",
        event=event,
    )


# 构造仍处于 draft 的 Event，供非激活业务终态验证。
def make_draft_event() -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=EVENT_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 成功路径必须先加入当前事务再显式提交，并返回同一个正式 Event。
def test_activated_event_is_added_and_committed_in_one_unit_of_work() -> None:
    processing_result = make_activated_result()
    unit_of_work = RecordingUnitOfWork()

    persisted_event = persist_activated_alpha0_event(
        processing_result=processing_result,
        unit_of_work=unit_of_work,
    )

    assert persisted_event is processing_result.event
    assert persisted_event.status is LifeObjectStatus.ACTIVE
    assert persisted_event.version == 1
    assert unit_of_work.enter_calls == 1
    assert unit_of_work.commit_calls == 1
    assert unit_of_work.rollback_calls == 0
    assert unit_of_work.committed_objects == [persisted_event]


# Repository 拒绝重复 ID 时不能提交，退出工作单元后回滚并保留原异常。
def test_duplicate_add_rolls_back_and_propagates() -> None:
    processing_result = make_activated_result()
    unit_of_work = RecordingUnitOfWork(fail_add=True)

    with pytest.raises(ObjectAlreadyExistsError):
        persist_activated_alpha0_event(
            processing_result=processing_result,
            unit_of_work=unit_of_work,
        )

    assert unit_of_work.commit_calls == 0
    assert unit_of_work.rollback_calls == 1
    assert unit_of_work.committed_objects == []


# commit 阶段也可能发生存储故障；此时不能返回成功并必须清理待写入对象。
def test_commit_failure_rolls_back_and_propagates() -> None:
    processing_result = make_activated_result()
    unit_of_work = RecordingUnitOfWork(fail_commit=True)

    with pytest.raises(StorageUnavailableError):
        persist_activated_alpha0_event(
            processing_result=processing_result,
            unit_of_work=unit_of_work,
        )

    assert unit_of_work.commit_calls == 1
    assert unit_of_work.rollback_calls == 1
    assert unit_of_work.committed_objects == []
    assert unit_of_work._life_objects.pending_additions == []


@pytest.mark.parametrize(
    "processing_result",
    [
        Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.DUPLICATE,
            reason="Trusted input record already exists",
            matched_object_id=MATCHED_EVENT_ID,
        ),
        Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.NEEDS_CLARIFICATION,
            reason="Title needs clarification",
            event=make_draft_event(),
            matched_object_id=MATCHED_EVENT_ID,
        ),
        Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.IGNORED,
            reason="No lasting management value",
        ),
        Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.REJECTED,
            reason="Candidate is outside Alpha 0 scope",
            event=make_draft_event(),
        ),
    ],
)
# 非激活业务终态必须在事务外拒绝，避免无意义的数据库访问或误保存草稿。
def test_non_activated_results_do_not_open_unit_of_work(
    processing_result: Alpha0EventProcessingResult,
) -> None:
    unit_of_work = RecordingUnitOfWork()

    with pytest.raises(ValueError, match="Only activated"):
        persist_activated_alpha0_event(
            processing_result=processing_result,
            unit_of_work=unit_of_work,
        )

    assert unit_of_work.enter_calls == 0
    assert unit_of_work.commit_calls == 0
    assert unit_of_work.rollback_calls == 0
