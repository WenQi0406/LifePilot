from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from lifepilot.domain.errors import (
    InvalidLifeObjectStatusTransitionError,
    InvalidTimestampError,
)
from lifepilot.domain.life_object import LifeObject, LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 27, 8, 0, tzinfo=UTC)


# 创建状态转换测试使用的最小 LifeObject。
def make_life_object() -> LifeObject:
    return LifeObject(
        object_id=uuid4(),
        user_id=uuid4(),
        title="Prepare project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 验证草稿可以激活，并统一更新时间且不改变身份和持久化版本。
def test_activate_transitions_draft_to_active() -> None:
    life_object = make_life_object()
    object_id = life_object.id
    user_id = life_object.user_id
    local_time = datetime(
        2026,
        10,
        27,
        18,
        30,
        tzinfo=timezone(timedelta(hours=8)),
    )

    life_object.activate(updated_at=local_time)

    assert life_object.status is LifeObjectStatus.ACTIVE
    assert life_object.updated_at == datetime(2026, 10, 27, 10, 30, tzinfo=UTC)
    assert life_object.created_at == CREATED_AT
    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.version == 1


# 验证无时区更新时间被拒绝，并且对象不会留下部分状态修改。
def test_activate_rejects_naive_timestamp_without_partial_change() -> None:
    life_object = make_life_object()

    with pytest.raises(InvalidTimestampError):
        life_object.activate(updated_at=datetime(2026, 10, 27, 10, 30))

    assert life_object.status is LifeObjectStatus.DRAFT
    assert life_object.updated_at == CREATED_AT
    assert life_object.version == 1


# 验证重复激活被拒绝，并保留第一次成功转换的时间和版本。
def test_activate_rejects_repeated_transition_without_partial_change() -> None:
    life_object = make_life_object()
    first_activation = datetime(2026, 10, 27, 9, 0, tzinfo=UTC)
    life_object.activate(updated_at=first_activation)

    with pytest.raises(
        InvalidLifeObjectStatusTransitionError,
        match="from active to active",
    ):
        life_object.activate(updated_at=datetime(2026, 10, 27, 10, 0, tzinfo=UTC))

    assert life_object.status is LifeObjectStatus.ACTIVE
    assert life_object.updated_at == first_activation
    assert life_object.version == 1
