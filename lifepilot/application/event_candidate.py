from uuid import UUID

from lifepilot.application.ports.clock import Clock
from lifepilot.application.ports.id_generator import IdGenerator
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.object_source import ObjectSource, SourceKind


# 使用可信的用户上下文和系统提供值，组装尚未正式接纳的 Event 草稿。
def build_draft_event(
    *,
    title: str,
    user_id: UUID,
    clock: Clock,
    id_generator: IdGenerator,
    input_record_id: UUID | None = None,
) -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=id_generator.new_id(),
        user_id=user_id,
        title=title,
        created_at=clock.now(),
        source=ObjectSource(
            kind=SourceKind.USER_INPUT,
            input_record_id=input_record_id,
        ),
    )
