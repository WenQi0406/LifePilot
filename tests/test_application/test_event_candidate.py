from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import pytest

from lifepilot.application.event_candidate import build_draft_event
from lifepilot.domain.errors import InvalidTimestampError, InvalidTitleError
from lifepilot.domain.event import DatePrecision
from lifepilot.domain.life_object import LifeObjectStatus, LifeObjectType
from lifepilot.domain.object_source import SourceKind

OBJECT_ID = UUID("c5a24f6b-cccd-42f4-b83f-c648b0269a1c")
USER_ID = UUID("6c04265a-1107-4076-9e5f-a69fc6764b1f")
INPUT_RECORD_ID = UUID("d3349437-746b-4d60-b2d8-14f19851e7ca")
CREATED_AT = datetime(2026, 10, 27, 8, 30, tzinfo=UTC)


@dataclass(frozen=True)
class FixedClock:
    current_time: datetime

    # 返回测试指定的时间，避免测试依赖真实系统时钟。
    def now(self) -> datetime:
        return self.current_time


@dataclass(frozen=True)
class FixedIdGenerator:
    object_id: UUID

    # 返回测试指定的 UUID，便于精确检查候选对象。
    def new_id(self) -> UUID:
        return self.object_id


# 验证 application 能把可信上下文组装成未激活、未保存的 Event 草稿。
def test_build_draft_event_uses_trusted_context_and_system_values() -> None:
    event = build_draft_event(
        title="  Dentist appointment  ",
        user_id=USER_ID,
        clock=FixedClock(CREATED_AT),
        id_generator=FixedIdGenerator(OBJECT_ID),
    )

    assert event.id == OBJECT_ID
    assert event.user_id == USER_ID
    assert event.type is LifeObjectType.EVENT
    assert event.title == "Dentist appointment"
    assert event.status is LifeObjectStatus.DRAFT
    assert event.version == 1
    assert event.created_at == CREATED_AT
    assert event.updated_at == CREATED_AT
    assert event.date_precision is DatePrecision.UNKNOWN
    assert event.start_time is None
    assert event.end_time is None
    assert event.date_window is None
    assert event.source.kind is SourceKind.USER_INPUT
    assert event.source.input_record_id is None


# 验证可信输入记录编号会随候选来源保存，而不会改变来源类型。
def test_build_draft_event_preserves_input_record_id() -> None:
    event = build_draft_event(
        title="Dentist appointment",
        user_id=USER_ID,
        clock=FixedClock(CREATED_AT),
        id_generator=FixedIdGenerator(OBJECT_ID),
        input_record_id=INPUT_RECORD_ID,
    )

    assert event.source.kind is SourceKind.USER_INPUT
    assert event.source.input_record_id == INPUT_RECORD_ID
    assert event.status is LifeObjectStatus.DRAFT


# 验证 application 不会绕过领域层的标题规则。
def test_build_draft_event_propagates_invalid_title() -> None:
    with pytest.raises(InvalidTitleError):
        build_draft_event(
            title="   ",
            user_id=USER_ID,
            clock=FixedClock(CREATED_AT),
            id_generator=FixedIdGenerator(OBJECT_ID),
        )


# 验证 application 不会替领域层猜测系统时间的时区。
def test_build_draft_event_propagates_invalid_clock_time() -> None:
    naive_time = CREATED_AT.replace(tzinfo=None)

    with pytest.raises(InvalidTimestampError):
        build_draft_event(
            title="Dentist appointment",
            user_id=USER_ID,
            clock=FixedClock(naive_time),
            id_generator=FixedIdGenerator(OBJECT_ID),
        )
