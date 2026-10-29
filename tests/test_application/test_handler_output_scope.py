from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import pytest

from lifepilot.application.handler_output_scope import (
    HandlerOutputScopeError,
    validate_alpha0_handler_output,
)
from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.application.none_handler import NoneHandlerOutcome, NoneHandlerResult
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("96feae90-a730-460f-8a27-0224589ddff8")
CANDIDATE_ID = UUID("fc89d066-372c-42a3-b860-ff2c0626f531")
CREATED_AT = datetime(2026, 10, 29, 9, 0, tzinfo=UTC)


@dataclass(frozen=True)
class TaskProducingOutput:
    task_title: str


@dataclass(frozen=True)
class ExtendedNoneHandlerResult(NoneHandlerResult):
    generated_task_title: str = "Unexpected task"


# 构造不同级别的路由结果，使测试聚焦输出与路由是否匹配。
def make_routing(
    level: InterventionLevel = InterventionLevel.NONE,
) -> InterventionRoutingResult:
    return InterventionRoutingResult(
        level=level,
        reason="Deterministic routing",
        confidence=1.0,
    )


# 构造保持 draft 的 Event，供合法保存建议测试使用。
def make_candidate() -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 合法保存建议通过检查后保持同一对象，避免校验层静默改写 Handler 结果。
def test_none_scope_accepts_store_recommendation() -> None:
    output = NoneHandlerResult(
        outcome=NoneHandlerOutcome.STORE_RECOMMENDATION,
        reason="Store this Event candidate",
        event_candidate=make_candidate(),
    )

    validated = validate_alpha0_handler_output(
        routing=make_routing(),
        output=output,
    )

    assert validated is output


# 忽略是 NONE Handler 的合法终止结果，同样不应被范围检查修改。
def test_none_scope_accepts_ignore_result() -> None:
    output = NoneHandlerResult(
        outcome=NoneHandlerOutcome.IGNORE,
        reason="No lasting management value",
    )

    validated = validate_alpha0_handler_output(
        routing=make_routing(),
        output=output,
    )

    assert validated is output


# NONE 不允许产生 Task；错误保留路由级别和实际类型供上层判断。
def test_none_scope_rejects_task_output() -> None:
    output = TaskProducingOutput(task_title="Unexpected task")

    with pytest.raises(HandlerOutputScopeError) as error_info:
        validate_alpha0_handler_output(routing=make_routing(), output=output)

    assert error_info.value.level is InterventionLevel.NONE
    assert error_info.value.output_type is TaskProducingOutput


# 子类即使保留 NONE 结果字段，也不能通过附加字段夹带越级产物。
def test_none_scope_rejects_extended_result_contract() -> None:
    output = ExtendedNoneHandlerResult(
        outcome=NoneHandlerOutcome.IGNORE,
        reason="Ignore while carrying an unexpected task",
    )

    with pytest.raises(HandlerOutputScopeError) as error_info:
        validate_alpha0_handler_output(routing=make_routing(), output=output)

    assert error_info.value.output_type is ExtendedNoneHandlerResult


# Alpha 0 校验器不能替尚未实现的其他级别认可输出。
def test_alpha0_scope_rejects_other_intervention_levels() -> None:
    output = NoneHandlerResult(
        outcome=NoneHandlerOutcome.IGNORE,
        reason="Valid NONE result for the wrong route",
    )

    with pytest.raises(HandlerOutputScopeError) as error_info:
        validate_alpha0_handler_output(
            routing=make_routing(InterventionLevel.REMINDER),
            output=output,
        )

    assert error_info.value.level is InterventionLevel.REMINDER
