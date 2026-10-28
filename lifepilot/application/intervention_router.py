from dataclasses import dataclass
from math import isfinite

from lifepilot.application.entity_resolution import (
    EntityResolutionOutcome,
    EntityResolutionResult,
)
from lifepilot.domain.event import Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.life_object import LifeObjectStatus


@dataclass(frozen=True)
class InterventionRoutingResult:
    level: InterventionLevel
    reason: str
    confidence: float

    # 保证路由结果始终可解释，并使用合法的有限置信度。
    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Intervention routing reason must not be blank")
        if not isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("Intervention routing confidence must be between 0 and 1")


# 将 Alpha 0 已确认的新 Event 候选路由到固定 NONE 处理链。
def route_alpha0_event(
    *,
    candidate: Event,
    entity_resolution: EntityResolutionResult,
) -> InterventionRoutingResult:
    # 重复或待澄清对象必须先结束对象识别流程，不能伪装成新对象继续路由。
    if entity_resolution.outcome is not EntityResolutionOutcome.NEW:
        raise ValueError("Only new Event candidates can enter Alpha 0 routing")

    # Router 只处理尚未正式接纳的候选，避免 active 对象重复进入创建链路。
    if candidate.status is not LifeObjectStatus.DRAFT:
        raise ValueError("Only draft Event candidates can enter Alpha 0 routing")

    return InterventionRoutingResult(
        level=InterventionLevel.NONE,
        reason="Alpha 0 stores the Event without generating tasks or plans",
        confidence=1.0,
    )
