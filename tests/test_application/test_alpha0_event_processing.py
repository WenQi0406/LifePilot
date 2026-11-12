from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

import pytest

from lifepilot.application.alpha0_event_processing import (
    Alpha0EventProcessingOutcome,
    Alpha0EventProcessingResult,
    process_alpha0_event_candidate,
)
from lifepilot.application.handler_registry import (
    Alpha0EventHandler,
    HandlerNotConfiguredError,
    HandlerRegistry,
    build_alpha0_handler_registry,
)
from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.application.none_handler import NoneHandlerOutcome, NoneHandlerResult
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
INPUT_RECORD_ID = UUID("c1682960-72aa-4211-9524-14b5fdcab458")
EXISTING_EVENT_ID = UUID("1cd7d0ab-b177-42f7-b84d-f13e4874371a")
CREATED_AT = datetime(2026, 10, 29, 9, 0, tzinfo=UTC)
ACTIVATED_AT = datetime(2026, 10, 29, 9, 5, tzinfo=UTC)


@dataclass
class FakeEventMatchFinder:
    input_record_match: UUID | None = None
    title_matches: tuple[UUID, ...] = ()
    fail_title_lookup: bool = False
    input_record_queries: list[tuple[UUID, UUID]] = field(default_factory=list)
    title_queries: list[tuple[UUID, str]] = field(default_factory=list)

    # 模拟可信输入记录匹配，并记录是否遵守用户隔离和查询顺序。
    def find_by_input_record_id(
        self,
        *,
        user_id: UUID,
        input_record_id: UUID,
    ) -> UUID | None:
        self.input_record_queries.append((user_id, input_record_id))
        return self.input_record_match

    # 模拟标题潜在匹配；故障用于证明查询失败不会被误报成新对象。
    def find_by_title(self, *, user_id: UUID, title: str) -> tuple[UUID, ...]:
        self.title_queries.append((user_id, title))
        if self.fail_title_lookup:
            raise RuntimeError("title lookup failed")
        return self.title_matches


@dataclass
class RecordingClock:
    current_time: datetime
    calls: int = 0

    # 记录读取次数，验证短路分支不会触发不需要的激活副作用。
    def now(self) -> datetime:
        self.calls += 1
        return self.current_time


class FailingClock:
    # 模拟激活前的基础设施故障，验证异常传播且候选保持 draft。
    def now(self) -> datetime:
        raise RuntimeError("Clock unavailable")


# 构造可切换身份证据和日期精度的 Alpha 0 Event 候选。
def make_candidate(
    *,
    input_record_id: UUID | None = None,
    precision: DatePrecision = DatePrecision.UNKNOWN,
) -> Event:
    return Event(
        date_precision=precision,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        start_time=CREATED_AT if precision is DatePrecision.EXACT else None,
        source=ObjectSource(
            kind=SourceKind.USER_INPUT,
            input_record_id=input_record_id,
        ),
    )


# 无匹配候选应依次通过完整链路，并且只在最终激活时读取一次 Clock。
def test_new_candidate_completes_alpha0_processing_chain() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)

    result = process_alpha0_event_candidate(
        candidate=candidate,
        match_finder=FakeEventMatchFinder(),
        registry=build_alpha0_handler_registry(),
        clock=clock,
    )

    assert result.outcome is Alpha0EventProcessingOutcome.ACTIVATED
    assert result.event is candidate
    assert candidate.status is LifeObjectStatus.ACTIVE
    assert candidate.updated_at == ACTIVATED_AT
    assert candidate.version == 1
    assert clock.calls == 1


# 输入记录 ID 命中属于明确重复，应跳过标题匹配和后续创建链路。
def test_duplicate_input_record_short_circuits_processing() -> None:
    candidate = make_candidate(input_record_id=INPUT_RECORD_ID)
    finder = FakeEventMatchFinder(input_record_match=EXISTING_EVENT_ID)
    clock = RecordingClock(ACTIVATED_AT)

    result = process_alpha0_event_candidate(
        candidate=candidate,
        match_finder=finder,
        registry=build_alpha0_handler_registry(),
        clock=clock,
    )

    assert result.outcome is Alpha0EventProcessingOutcome.DUPLICATE
    assert result.event is None
    assert result.matched_object_id == EXISTING_EVENT_ID
    assert finder.title_queries == []
    assert candidate.status is LifeObjectStatus.DRAFT
    assert clock.calls == 0


# 同标题只产生待澄清结果，不能自动认定重复或继续激活。
def test_title_match_returns_clarification_without_activation() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)

    result = process_alpha0_event_candidate(
        candidate=candidate,
        match_finder=FakeEventMatchFinder(title_matches=(EXISTING_EVENT_ID,)),
        registry=build_alpha0_handler_registry(),
        clock=clock,
    )

    assert result.outcome is Alpha0EventProcessingOutcome.NEEDS_CLARIFICATION
    assert result.event is candidate
    assert result.matched_object_id == EXISTING_EVENT_ID
    assert candidate.status is LifeObjectStatus.DRAFT
    assert clock.calls == 0


# 当前 Alpha 0 不接纳准确日期，拒绝应作为业务结果返回而非系统异常。
def test_inadmissible_candidate_returns_rejected_without_activation() -> None:
    candidate = make_candidate(precision=DatePrecision.EXACT)
    clock = RecordingClock(ACTIVATED_AT)

    result = process_alpha0_event_candidate(
        candidate=candidate,
        match_finder=FakeEventMatchFinder(),
        registry=build_alpha0_handler_registry(),
        clock=clock,
    )

    assert result.outcome is Alpha0EventProcessingOutcome.REJECTED
    assert result.event is candidate
    assert "unknown date precision" in result.reason
    assert candidate.status is LifeObjectStatus.DRAFT
    assert clock.calls == 0


# 自定义合法 NONE Handler 可选择忽略，且忽略分支不进入校验和激活。
def test_ignore_handler_short_circuits_admission_and_activation() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)

    def ignore_handler(
        *,
        candidate: Event,
        routing: InterventionRoutingResult,
    ) -> NoneHandlerResult:
        return NoneHandlerResult(
            outcome=NoneHandlerOutcome.IGNORE,
            reason="This input has no lasting management value",
        )

    registry: HandlerRegistry[Alpha0EventHandler] = HandlerRegistry(
        {InterventionLevel.NONE: ignore_handler}
    )

    result = process_alpha0_event_candidate(
        candidate=candidate,
        match_finder=FakeEventMatchFinder(),
        registry=registry,
        clock=clock,
    )

    assert result.outcome is Alpha0EventProcessingOutcome.IGNORED
    assert result.event is None
    assert candidate.status is LifeObjectStatus.DRAFT
    assert clock.calls == 0


# 匹配查询故障属于系统失败，不能降级为 NEW 后继续创建。
def test_match_finder_failure_propagates_without_activation() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)

    with pytest.raises(RuntimeError, match="title lookup failed"):
        process_alpha0_event_candidate(
            candidate=candidate,
            match_finder=FakeEventMatchFinder(fail_title_lookup=True),
            registry=build_alpha0_handler_registry(),
            clock=clock,
        )

    assert candidate.status is LifeObjectStatus.DRAFT
    assert clock.calls == 0


# Registry 缺少 NONE 是配置错误，不能跳过 Handler 或自动选择替代策略。
def test_missing_handler_configuration_propagates() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)
    registry: HandlerRegistry[Alpha0EventHandler] = HandlerRegistry({})

    with pytest.raises(HandlerNotConfiguredError):
        process_alpha0_event_candidate(
            candidate=candidate,
            match_finder=FakeEventMatchFinder(),
            registry=registry,
            clock=clock,
        )

    assert candidate.status is LifeObjectStatus.DRAFT
    assert clock.calls == 0


# Clock 失败发生在最终状态转换前，异常向上传播且不留下部分激活状态。
def test_clock_failure_propagates_without_partial_activation() -> None:
    candidate = make_candidate()

    with pytest.raises(RuntimeError, match="Clock unavailable"):
        process_alpha0_event_candidate(
            candidate=candidate,
            match_finder=FakeEventMatchFinder(),
            registry=build_alpha0_handler_registry(),
            clock=FailingClock(),
        )

    assert candidate.status is LifeObjectStatus.DRAFT
    assert candidate.updated_at == CREATED_AT


# 统一结果本身也拒绝矛盾字段，避免 API 层收到含糊的成功结构。
def test_processing_result_rejects_inconsistent_activated_event() -> None:
    with pytest.raises(ValueError, match="requires an active Event"):
        Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.ACTIVATED,
            reason="Pretend activation succeeded",
            event=make_candidate(),
        )
