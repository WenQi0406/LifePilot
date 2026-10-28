from datetime import UTC, datetime, timedelta
from math import inf, nan
from uuid import UUID

import pytest

from lifepilot.application.entity_resolution import (
    EntityResolutionOutcome,
    EntityResolutionResult,
)
from lifepilot.application.intervention_router import (
    InterventionRoutingResult,
    route_alpha0_event,
)
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
MATCHED_OBJECT_ID = UUID("812a859f-6ab4-415f-97fd-bb394875d6f7")
CREATED_AT = datetime(2026, 10, 28, 9, 0, tzinfo=UTC)


# 构造保持 draft 的最小 Event 候选，供路由边界测试使用。
def make_candidate() -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 构造对象识别结果，使测试只关注 Router 的分支行为。
def make_resolution(outcome: EntityResolutionOutcome) -> EntityResolutionResult:
    return EntityResolutionResult(
        outcome=outcome,
        reason="Entity resolution completed",
        matched_object_id=(
            MATCHED_OBJECT_ID if outcome is EntityResolutionOutcome.DUPLICATE else None
        ),
    )


# 验证 Alpha 0 的新 draft Event 固定路由到 NONE，且结果可解释。
def test_new_draft_event_routes_to_none() -> None:
    result = route_alpha0_event(
        candidate=make_candidate(),
        entity_resolution=make_resolution(EntityResolutionOutcome.NEW),
    )

    assert result.level is InterventionLevel.NONE
    assert result.reason == "Alpha 0 stores the Event without generating tasks or plans"
    assert result.confidence == 1.0


# 验证重复和待澄清对象不会绕过对象识别阶段进入 Router。
@pytest.mark.parametrize(
    "outcome",
    [
        EntityResolutionOutcome.DUPLICATE,
        EntityResolutionOutcome.NEEDS_CLARIFICATION,
    ],
)
def test_non_new_resolution_cannot_enter_alpha0_routing(
    outcome: EntityResolutionOutcome,
) -> None:
    with pytest.raises(ValueError, match="Only new Event candidates"):
        route_alpha0_event(
            candidate=make_candidate(),
            entity_resolution=make_resolution(outcome),
        )


# 验证已激活对象不能重新进入创建路由链。
def test_active_event_cannot_enter_alpha0_routing() -> None:
    candidate = make_candidate()
    candidate.activate(updated_at=CREATED_AT + timedelta(minutes=1))

    with pytest.raises(ValueError, match="Only draft Event candidates"):
        route_alpha0_event(
            candidate=candidate,
            entity_resolution=make_resolution(EntityResolutionOutcome.NEW),
        )


# 验证路由结果必须提供非空解释原因。
@pytest.mark.parametrize("reason", ["", "   ", "\t\n"])
def test_routing_result_rejects_blank_reason(reason: str) -> None:
    with pytest.raises(ValueError, match="reason must not be blank"):
        InterventionRoutingResult(
            level=InterventionLevel.NONE,
            reason=reason,
            confidence=1.0,
        )


# 验证路由置信度必须是零到一之间的有限数值。
@pytest.mark.parametrize("confidence", [-0.1, 1.1, nan, inf])
def test_routing_result_rejects_invalid_confidence(confidence: float) -> None:
    with pytest.raises(ValueError, match="confidence must be between 0 and 1"):
        InterventionRoutingResult(
            level=InterventionLevel.NONE,
            reason="Deterministic Alpha 0 policy",
            confidence=confidence,
        )
