from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from lifepilot.application.entity_resolution import (
    EntityResolutionOutcome,
    resolve_event_candidate,
)
from lifepilot.application.event_activation import activate_admitted_alpha0_event
from lifepilot.application.event_admission import (
    EventAdmissionOutcome,
    validate_alpha0_event_admission,
)
from lifepilot.application.handler_output_scope import (
    validate_alpha0_handler_output,
)
from lifepilot.application.handler_registry import Alpha0EventHandler, HandlerRegistry
from lifepilot.application.intervention_router import route_alpha0_event
from lifepilot.application.none_handler import NoneHandlerOutcome
from lifepilot.application.ports.clock import Clock
from lifepilot.application.ports.event_match_finder import EventMatchFinder
from lifepilot.domain.event import Event
from lifepilot.domain.life_object import LifeObjectStatus


class Alpha0EventProcessingOutcome(StrEnum):
    ACTIVATED = "activated"
    DUPLICATE = "duplicate"
    NEEDS_CLARIFICATION = "needs_clarification"
    IGNORED = "ignored"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Alpha0EventProcessingResult:
    outcome: Alpha0EventProcessingOutcome
    reason: str
    event: Event | None = None
    matched_object_id: UUID | None = None

    # 统一结果约束每个业务分支可携带的数据，避免上层猜测字段组合。
    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Alpha 0 processing reason must not be blank")

        if self.outcome is Alpha0EventProcessingOutcome.ACTIVATED:
            if self.event is None or self.event.status is not LifeObjectStatus.ACTIVE:
                raise ValueError("Activated result requires an active Event")
            if self.matched_object_id is not None:
                raise ValueError("Activated result must not reference another object")
            return

        if self.outcome is Alpha0EventProcessingOutcome.DUPLICATE:
            if self.event is not None or self.matched_object_id is None:
                raise ValueError(
                    "Duplicate result requires only a matched object reference"
                )
            return

        if self.outcome in {
            Alpha0EventProcessingOutcome.NEEDS_CLARIFICATION,
            Alpha0EventProcessingOutcome.REJECTED,
        }:
            if self.event is None or self.event.status is not LifeObjectStatus.DRAFT:
                raise ValueError(
                    "Clarification and rejection results require a draft Event"
                )
            if (
                self.outcome is Alpha0EventProcessingOutcome.REJECTED
                and self.matched_object_id is not None
            ):
                raise ValueError("Rejected result must not reference another object")
            return

        if self.event is not None or self.matched_object_id is not None:
            raise ValueError("Ignored result must not contain an Event reference")


# 串联 Alpha 0 Event 的内存处理链；正常业务分支返回结果，系统故障继续抛出。
def process_alpha0_event_candidate(
    *,
    candidate: Event,
    match_finder: EventMatchFinder,
    registry: HandlerRegistry[Alpha0EventHandler],
    clock: Clock,
) -> Alpha0EventProcessingResult:
    resolution = resolve_event_candidate(
        candidate=candidate,
        match_finder=match_finder,
    )

    if resolution.outcome is EntityResolutionOutcome.DUPLICATE:
        # 可信输入记录已关联已有对象时直接返回，禁止重复创建或激活候选。
        return Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.DUPLICATE,
            reason=resolution.reason,
            matched_object_id=resolution.matched_object_id,
        )

    if resolution.outcome is EntityResolutionOutcome.NEEDS_CLARIFICATION:
        # 同标题仅是潜在匹配，保留草稿供后续澄清，不替用户合并对象。
        return Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.NEEDS_CLARIFICATION,
            reason=resolution.reason,
            event=candidate,
            matched_object_id=resolution.matched_object_id,
        )

    routing = route_alpha0_event(
        candidate=candidate,
        entity_resolution=resolution,
    )
    handler = registry.get(routing.level)
    raw_output = handler(candidate=candidate, routing=routing)
    handler_output = validate_alpha0_handler_output(
        routing=routing,
        output=raw_output,
    )

    if handler_output.outcome is NoneHandlerOutcome.IGNORE:
        # 忽略是合法终态，不应继续进入接纳校验或读取激活时间。
        return Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.IGNORED,
            reason=handler_output.reason,
        )

    admission = validate_alpha0_event_admission(handler_output)
    if admission.outcome is EventAdmissionOutcome.REJECTED:
        # 业务规则拒绝与系统异常不同：返回原因并保持候选为 draft。
        return Alpha0EventProcessingResult(
            outcome=Alpha0EventProcessingOutcome.REJECTED,
            reason=admission.reason,
            event=admission.event_candidate,
        )

    activated_event = activate_admitted_alpha0_event(
        admission=admission,
        clock=clock,
    )
    return Alpha0EventProcessingResult(
        outcome=Alpha0EventProcessingOutcome.ACTIVATED,
        reason="Event candidate completed Alpha 0 processing and was activated",
        event=activated_event,
    )
