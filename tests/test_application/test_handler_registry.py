from datetime import UTC, datetime
from uuid import UUID

import pytest

from lifepilot.application.handler_registry import (
    HandlerNotConfiguredError,
    HandlerRegistry,
    build_alpha0_handler_registry,
)
from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.application.none_handler import (
    NoneHandlerOutcome,
    handle_alpha0_none,
)
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
CREATED_AT = datetime(2026, 10, 28, 9, 0, tzinfo=UTC)


# 构造最小候选和路由结果，验证 Registry 解析后的实际调用链。
def make_handler_input() -> tuple[Event, InterventionRoutingResult]:
    candidate = Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )
    routing = InterventionRoutingResult(
        level=InterventionLevel.NONE,
        reason="Deterministic Alpha 0 routing",
        confidence=1.0,
    )
    return candidate, routing


# Alpha 0 工厂固定把 NONE 映射到已经实现的专用 Handler。
def test_alpha0_registry_resolves_none_handler() -> None:
    registry = build_alpha0_handler_registry()

    handler = registry.get(InterventionLevel.NONE)

    assert handler is handle_alpha0_none


# Registry 返回的是可执行策略，而不是仅供展示的 Handler 名称。
def test_resolved_none_handler_executes_alpha0_flow() -> None:
    candidate, routing = make_handler_input()
    handler = build_alpha0_handler_registry().get(routing.level)

    result = handler(candidate=candidate, routing=routing)

    assert result.outcome is NoneHandlerOutcome.STORE_RECOMMENDATION
    assert result.event_candidate is candidate


# 未实现级别属于配置缺失，不能静默降级为 NONE。
@pytest.mark.parametrize(
    "level",
    [
        InterventionLevel.REMINDER,
        InterventionLevel.SIMPLE_TASK,
        InterventionLevel.PREPARATION_PLAN,
        InterventionLevel.FULL_WORKFLOW,
    ],
)
def test_alpha0_registry_rejects_unconfigured_levels(
    level: InterventionLevel,
) -> None:
    registry = build_alpha0_handler_registry()

    with pytest.raises(HandlerNotConfiguredError) as error_info:
        registry.get(level)

    assert error_info.value.level is level
    assert level.value in str(error_info.value)


# Registry 复制初始配置，避免外部可变字典成为隐藏的运行时开关。
def test_registry_isolated_from_external_mapping_changes() -> None:
    handlers = {InterventionLevel.NONE: handle_alpha0_none}
    registry = HandlerRegistry(handlers)

    handlers.clear()

    assert registry.get(InterventionLevel.NONE) is handle_alpha0_none
