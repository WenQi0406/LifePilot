from dataclasses import dataclass
from enum import StrEnum

from lifepilot.application.none_handler import NoneHandlerOutcome, NoneHandlerResult
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import SourceKind


class EventAdmissionOutcome(StrEnum):
    PASSED = "passed"
    REJECTED = "rejected"


# 返回当前 Alpha 0 边界下的拒绝原因；None 表示候选满足全部接纳条件。
def _alpha0_rejection_reason(candidate: Event) -> str | None:
    if candidate.status is not LifeObjectStatus.DRAFT:
        return "Event candidate must remain draft until admission"

    if candidate.date_precision is not DatePrecision.UNKNOWN:
        return "Alpha 0 only accepts Events with unknown date precision"

    if candidate.source.kind is not SourceKind.USER_INPUT:
        return "Alpha 0 only accepts Events created from user input"

    return None


@dataclass(frozen=True)
class EventAdmissionResult:
    outcome: EventAdmissionOutcome
    reason: str
    event_candidate: Event

    # 结果必须可解释，且通过结果不能绕过 Alpha 0 的确定性边界。
    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Event admission reason must not be blank")

        rejection_reason = _alpha0_rejection_reason(self.event_candidate)
        if (
            self.outcome is EventAdmissionOutcome.PASSED
            and rejection_reason is not None
        ):
            raise ValueError(
                "Passed Event admission result requires an admissible candidate"
            )


# 校验 NONE Handler 的保存建议是否满足 Alpha 0 Event 接纳条件。
def validate_alpha0_event_admission(
    output: NoneHandlerResult,
) -> EventAdmissionResult:
    if output.outcome is NoneHandlerOutcome.IGNORE:
        # 忽略表示流程已经结束，把它送入接纳校验属于 application 编排错误。
        raise ValueError(
            "Ignored NONE Handler output must not enter admission validation"
        )

    candidate = output.event_candidate
    if candidate is None:
        # NoneHandlerResult 已禁止此组合；保留检查以守住运行时边界。
        raise ValueError("Store recommendation requires an Event candidate")

    rejection_reason = _alpha0_rejection_reason(candidate)
    if rejection_reason is not None:
        return EventAdmissionResult(
            outcome=EventAdmissionOutcome.REJECTED,
            reason=rejection_reason,
            event_candidate=candidate,
        )

    return EventAdmissionResult(
        outcome=EventAdmissionOutcome.PASSED,
        reason="Event candidate satisfies the Alpha 0 admission rules",
        event_candidate=candidate,
    )
