from lifepilot.application.event_admission import (
    EventAdmissionOutcome,
    EventAdmissionResult,
)
from lifepilot.application.ports.clock import Clock
from lifepilot.domain.event import Event


# 将通过接纳校验的 Alpha 0 Event 交给领域状态机激活。
def activate_admitted_alpha0_event(
    *,
    admission: EventAdmissionResult,
    clock: Clock,
) -> Event:
    if admission.outcome is not EventAdmissionOutcome.PASSED:
        # 被拒绝的候选必须保持 draft，且不应为无效操作读取系统时间。
        raise ValueError("Only passed Event admission results can be activated")

    candidate = admission.event_candidate
    # application 只提供可信时间；状态转换及失败原子性继续由 domain 保证。
    candidate.activate(updated_at=clock.now())
    return candidate
