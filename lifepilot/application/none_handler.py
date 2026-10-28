from dataclasses import dataclass
from enum import StrEnum

from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.domain.event import Event
from lifepilot.domain.intervention import InterventionLevel
from lifepilot.domain.life_object import LifeObjectStatus


# 结果类型服务 application 编排，不会增加 Event 的领域状态。
class NoneHandlerOutcome(StrEnum):
    STORE_RECOMMENDATION = "store_recommendation"
    IGNORE = "ignore"


@dataclass(frozen=True)
class NoneHandlerResult:
    outcome: NoneHandlerOutcome
    reason: str
    event_candidate: Event | None = None

    # 通过结果不变量排除“说要保存却没有候选”等矛盾组合。
    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("NONE Handler reason must not be blank")

        if (
            self.outcome is NoneHandlerOutcome.STORE_RECOMMENDATION
            and self.event_candidate is None
        ):
            raise ValueError("Store recommendation requires an Event candidate")

        if (
            self.outcome is NoneHandlerOutcome.STORE_RECOMMENDATION
            and self.event_candidate is not None
            and self.event_candidate.status is not LifeObjectStatus.DRAFT
        ):
            raise ValueError("Store recommendation requires a draft Event candidate")

        if (
            self.outcome is NoneHandlerOutcome.IGNORE
            and self.event_candidate is not None
        ):
            raise ValueError("Ignore result must not contain an Event candidate")


# 将 Alpha 0 的 NONE 路由转换为待校验的保存建议，不直接执行持久化。
def handle_alpha0_none(
    *,
    candidate: Event,
    routing: InterventionRoutingResult,
) -> NoneHandlerResult:
    # 专用 Handler 只接受自己的路由级别，避免不同处理链之间静默串线。
    if routing.level is not InterventionLevel.NONE:
        raise ValueError("NONE Handler requires a NONE routing result")

    # 保存建议只能针对尚未正式接纳的候选，active Event 不得重走创建链。
    if candidate.status is not LifeObjectStatus.DRAFT:
        raise ValueError("NONE Handler requires a draft Event candidate")

    # Alpha 0 的明确 Event 输入暂时总是建议保存；后续仍需确定性校验。
    return NoneHandlerResult(
        outcome=NoneHandlerOutcome.STORE_RECOMMENDATION,
        reason="Alpha 0 recommends storing the Event without tasks or plans",
        event_candidate=candidate,
    )
