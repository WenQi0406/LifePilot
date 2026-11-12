from lifepilot.application.alpha0_event_processing import (
    Alpha0EventProcessingOutcome,
    Alpha0EventProcessingResult,
)
from lifepilot.application.ports.unit_of_work import UnitOfWork
from lifepilot.domain.event import Event


# 在同一个工作单元中新增并提交已激活的 Alpha 0 Event。
def persist_activated_alpha0_event(
    *,
    processing_result: Alpha0EventProcessingResult,
    unit_of_work: UnitOfWork,
) -> Event:
    if processing_result.outcome is not Alpha0EventProcessingOutcome.ACTIVATED:
        # 其他业务终态没有可正式保存的 active Event，不应开启数据库事务。
        raise ValueError("Only activated Alpha 0 Events can be persisted")

    event = processing_result.event
    if event is None:
        # 结果类型已禁止该组合；保留运行时检查以守住持久化入口。
        raise ValueError("Activated Alpha 0 result must contain an Event")

    with unit_of_work as current:
        # Repository 只把新对象加入当前事务；成功含义由随后显式提交决定。
        current.life_objects.add(event)
        current.commit()

    return event
