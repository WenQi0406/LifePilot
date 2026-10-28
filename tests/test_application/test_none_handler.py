from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.application.none_handler import (
    NoneHandlerOutcome,
    NoneHandlerResult,
    handle_alpha0_none,
)
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
CREATED_AT = datetime(2026, 10, 28, 9, 0, tzinfo=UTC)


# 构造最小 Event 草稿，使测试聚焦 NONE Handler 的输入和输出边界。
def make_candidate() -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 构造已校验的路由结果，不让测试依赖 Router 的具体决策过程。
def make_routing(
    level: InterventionLevel = InterventionLevel.NONE,
) -> InterventionRoutingResult:
    return InterventionRoutingResult(
        level=level,
        reason="Deterministic Alpha 0 routing",
        confidence=1.0,
    )


# 明确提交的新 Event 在 Alpha 0 中形成保存建议，但不会在 Handler 内激活或写库。
def test_alpha0_none_handler_recommends_storing_draft_event() -> None:
    candidate = make_candidate()

    result = handle_alpha0_none(candidate=candidate, routing=make_routing())

    assert result.outcome is NoneHandlerOutcome.STORE_RECOMMENDATION
    assert result.event_candidate is candidate
    assert (
        result.reason == "Alpha 0 recommends storing the Event without tasks or plans"
    )
    assert candidate.status is LifeObjectStatus.DRAFT


# 忽略结果只说明结束原因，不能同时夹带一个待保存候选。
def test_ignore_result_contains_reason_without_event_candidate() -> None:
    result = NoneHandlerResult(
        outcome=NoneHandlerOutcome.IGNORE,
        reason="The input has no lasting management value",
    )

    assert result.outcome is NoneHandlerOutcome.IGNORE
    assert result.event_candidate is None


# 保存建议必须指出后续应校验的 Event，不能只返回一个模糊标志。
def test_store_recommendation_requires_event_candidate() -> None:
    with pytest.raises(ValueError, match="requires an Event candidate"):
        NoneHandlerResult(
            outcome=NoneHandlerOutcome.STORE_RECOMMENDATION,
            reason="Store this candidate",
        )


# 即使绕过 Handler 直接构造结果，也不能建议保存已经 active 的 Event。
def test_store_recommendation_rejects_active_event() -> None:
    candidate = make_candidate()
    candidate.activate(updated_at=CREATED_AT + timedelta(minutes=1))

    with pytest.raises(ValueError, match="requires a draft Event candidate"):
        NoneHandlerResult(
            outcome=NoneHandlerOutcome.STORE_RECOMMENDATION,
            reason="Store this candidate",
            event_candidate=candidate,
        )


# 忽略与保存是互斥分支，防止候选被上层误送入持久化流程。
def test_ignore_result_rejects_event_candidate() -> None:
    with pytest.raises(ValueError, match="must not contain an Event candidate"):
        NoneHandlerResult(
            outcome=NoneHandlerOutcome.IGNORE,
            reason="Ignore this input",
            event_candidate=make_candidate(),
        )


# Handler 结果必须始终可解释，便于 API 响应和后续审计。
@pytest.mark.parametrize("reason", ["", "   ", "\t\n"])
def test_none_handler_result_rejects_blank_reason(reason: str) -> None:
    with pytest.raises(ValueError, match="reason must not be blank"):
        NoneHandlerResult(
            outcome=NoneHandlerOutcome.IGNORE,
            reason=reason,
        )


# 其他介入级别必须进入各自 Handler，不能借用 NONE 分支降级处理。
def test_none_handler_rejects_other_intervention_levels() -> None:
    with pytest.raises(ValueError, match="requires a NONE routing result"):
        handle_alpha0_none(
            candidate=make_candidate(),
            routing=make_routing(InterventionLevel.REMINDER),
        )


# 已接纳 Event 不能再次进入创建 Handler，避免重复保存建议。
def test_none_handler_rejects_active_event() -> None:
    candidate = make_candidate()
    candidate.activate(updated_at=CREATED_AT + timedelta(minutes=1))

    with pytest.raises(ValueError, match="requires a draft Event candidate"):
        handle_alpha0_none(candidate=candidate, routing=make_routing())
