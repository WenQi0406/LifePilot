from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import pytest

from lifepilot.application.event_activation import activate_admitted_alpha0_event
from lifepilot.application.event_admission import (
    EventAdmissionOutcome,
    EventAdmissionResult,
)
from lifepilot.domain.errors import (
    InvalidLifeObjectStatusTransitionError,
    InvalidTimestampError,
)
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
CREATED_AT = datetime(2026, 10, 29, 9, 0, tzinfo=UTC)
ACTIVATED_AT = datetime(2026, 10, 29, 9, 5, tzinfo=UTC)


@dataclass
class RecordingClock:
    current_time: datetime
    calls: int = 0

    # 记录调用次数，验证拒绝路径不会读取不需要的系统时间。
    def now(self) -> datetime:
        self.calls += 1
        return self.current_time


class FailingClock:
    # 模拟基础设施失败，验证 application 不吞掉异常或报告成功。
    def now(self) -> datetime:
        raise RuntimeError("Clock unavailable")


# 构造 Alpha 0 支持的最小 Event，激活前保持 draft 和版本 1。
def make_candidate() -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 构造接纳结果，使测试聚焦 application 与 domain 状态机的衔接。
def make_admission(
    *,
    candidate: Event,
    outcome: EventAdmissionOutcome = EventAdmissionOutcome.PASSED,
) -> EventAdmissionResult:
    return EventAdmissionResult(
        outcome=outcome,
        reason="Admission completed",
        event_candidate=candidate,
    )


# 通过结果使用 Clock 时间激活同一 Event，但不提前推进持久化版本。
def test_passed_event_admission_activates_candidate() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)

    activated = activate_admitted_alpha0_event(
        admission=make_admission(candidate=candidate),
        clock=clock,
    )

    assert activated is candidate
    assert candidate.status is LifeObjectStatus.ACTIVE
    assert candidate.updated_at == ACTIVATED_AT
    assert candidate.id == CANDIDATE_ID
    assert candidate.version == 1
    assert clock.calls == 1


# 被拒绝的接纳结果不得读取 Clock，也不得改变候选状态。
def test_rejected_admission_does_not_activate_or_read_clock() -> None:
    candidate = make_candidate()
    clock = RecordingClock(ACTIVATED_AT)

    with pytest.raises(ValueError, match="Only passed Event admission results"):
        activate_admitted_alpha0_event(
            admission=make_admission(
                candidate=candidate,
                outcome=EventAdmissionOutcome.REJECTED,
            ),
            clock=clock,
        )

    assert candidate.status is LifeObjectStatus.DRAFT
    assert candidate.updated_at == CREATED_AT
    assert clock.calls == 0


# Clock 故障必须传播，Event 保持调用前状态，不能报告部分成功。
def test_clock_failure_does_not_partially_activate_event() -> None:
    candidate = make_candidate()

    with pytest.raises(RuntimeError, match="Clock unavailable"):
        activate_admitted_alpha0_event(
            admission=make_admission(candidate=candidate),
            clock=FailingClock(),
        )

    assert candidate.status is LifeObjectStatus.DRAFT
    assert candidate.updated_at == CREATED_AT


# application 不猜测无时区时间，继续由 domain 拒绝并保证失败原子性。
def test_naive_clock_time_is_rejected_without_partial_activation() -> None:
    candidate = make_candidate()
    naive_time = ACTIVATED_AT.replace(tzinfo=None)

    with pytest.raises(InvalidTimestampError):
        activate_admitted_alpha0_event(
            admission=make_admission(candidate=candidate),
            clock=RecordingClock(naive_time),
        )

    assert candidate.status is LifeObjectStatus.DRAFT
    assert candidate.updated_at == CREATED_AT


# 接纳后状态若已变化，domain 必须拒绝重复激活而不是覆盖新状态。
def test_stale_passed_result_cannot_activate_event_twice() -> None:
    candidate = make_candidate()
    admission = make_admission(candidate=candidate)
    candidate.activate(updated_at=ACTIVATED_AT)

    with pytest.raises(InvalidLifeObjectStatusTransitionError):
        activate_admitted_alpha0_event(
            admission=admission,
            clock=RecordingClock(datetime(2026, 10, 29, 9, 10, tzinfo=UTC)),
        )

    assert candidate.status is LifeObjectStatus.ACTIVE
    assert candidate.updated_at == ACTIVATED_AT
    assert candidate.version == 1
