from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from lifepilot.application.event_admission import (
    EventAdmissionOutcome,
    EventAdmissionResult,
    validate_alpha0_event_admission,
)
from lifepilot.application.none_handler import NoneHandlerOutcome, NoneHandlerResult
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
CREATED_AT = datetime(2026, 10, 29, 9, 0, tzinfo=UTC)


# 构造可切换日期精度和来源的 draft Event，聚焦 application 接纳边界。
def make_candidate(
    *,
    precision: DatePrecision = DatePrecision.UNKNOWN,
    source_kind: SourceKind = SourceKind.USER_INPUT,
) -> Event:
    return Event(
        date_precision=precision,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        start_time=CREATED_AT if precision is DatePrecision.EXACT else None,
        source=ObjectSource(kind=source_kind),
    )


# 保存建议是进入接纳校验的唯一 NONE 分支。
def make_store_output(candidate: Event) -> NoneHandlerResult:
    return NoneHandlerResult(
        outcome=NoneHandlerOutcome.STORE_RECOMMENDATION,
        reason="Store this Event candidate",
        event_candidate=candidate,
    )


# 最小用户输入 Event 通过接纳校验，但校验层不提前激活对象。
def test_unknown_user_input_event_passes_alpha0_admission() -> None:
    candidate = make_candidate()

    result = validate_alpha0_event_admission(make_store_output(candidate))

    assert result.outcome is EventAdmissionOutcome.PASSED
    assert result.event_candidate is candidate
    assert candidate.status is LifeObjectStatus.DRAFT


# 其他日期精度属于后续 Alpha，当前必须明确拒绝而不是假装支持。
@pytest.mark.parametrize(
    "precision",
    [
        DatePrecision.EXACT,
        DatePrecision.DAY,
        DatePrecision.WEEK,
        DatePrecision.MONTH,
        DatePrecision.SEASON,
    ],
)
def test_non_unknown_precision_is_rejected(precision: DatePrecision) -> None:
    candidate = make_candidate(precision=precision)

    result = validate_alpha0_event_admission(make_store_output(candidate))

    assert result.outcome is EventAdmissionOutcome.REJECTED
    assert "unknown date precision" in result.reason
    assert candidate.status is LifeObjectStatus.DRAFT


# Alpha 0 创建入口只接纳用户输入来源，不接受系统生成对象冒充输入结果。
def test_system_generated_event_is_rejected() -> None:
    candidate = make_candidate(source_kind=SourceKind.SYSTEM_GENERATED)

    result = validate_alpha0_event_admission(make_store_output(candidate))

    assert result.outcome is EventAdmissionOutcome.REJECTED
    assert "user input" in result.reason


# Handler 结果冻结的是引用；候选后来变为 active 时必须按最新状态重新拒绝。
def test_candidate_activated_after_handler_is_rejected() -> None:
    candidate = make_candidate()
    output = make_store_output(candidate)
    candidate.activate(updated_at=CREATED_AT + timedelta(minutes=1))

    result = validate_alpha0_event_admission(output)

    assert result.outcome is EventAdmissionOutcome.REJECTED
    assert "remain draft" in result.reason


# 忽略结果应直接结束，不能伪装成接纳失败或继续进入激活流程。
def test_ignore_result_does_not_enter_admission_validation() -> None:
    output = NoneHandlerResult(
        outcome=NoneHandlerOutcome.IGNORE,
        reason="No lasting management value",
    )

    with pytest.raises(ValueError, match="must not enter admission validation"):
        validate_alpha0_event_admission(output)


# 直接构造通过结果也必须满足相同边界，不能绕过校验函数伪造成功。
def test_passed_result_rejects_inadmissible_candidate() -> None:
    with pytest.raises(ValueError, match="requires an admissible candidate"):
        EventAdmissionResult(
            outcome=EventAdmissionOutcome.PASSED,
            reason="Pretend this candidate passed",
            event_candidate=make_candidate(precision=DatePrecision.MONTH),
        )


# 接纳结果必须保留非空解释，供后续 API 和审计使用。
@pytest.mark.parametrize("reason", ["", "   ", "\t\n"])
def test_admission_result_rejects_blank_reason(reason: str) -> None:
    with pytest.raises(ValueError, match="reason must not be blank"):
        EventAdmissionResult(
            outcome=EventAdmissionOutcome.REJECTED,
            reason=reason,
            event_candidate=make_candidate(),
        )
