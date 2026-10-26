from datetime import UTC, datetime
from uuid import uuid4

import pytest

from lifepilot.domain.errors import InvalidVersionError
from lifepilot.domain.life_object import LifeObject, LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 26, 8, 0, tzinfo=UTC)


# 创建版本规则测试使用的最小 LifeObject。
def make_life_object() -> LifeObject:
    return LifeObject(
        object_id=uuid4(),
        user_id=uuid4(),
        title="Prepare weekly review",
        created_at=CREATED_AT,
        description="Review completed tasks",
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 验证每次持久化成功只能把版本连续推进一次。
def test_record_persisted_version_advances_sequentially() -> None:
    life_object = make_life_object()

    life_object.record_persisted_version(2)
    life_object.record_persisted_version(3)

    assert life_object.version == 3


# 验证版本推进不会修改对象的其他领域信息。
def test_record_persisted_version_preserves_other_fields() -> None:
    life_object = make_life_object()
    original_fields = (
        life_object.id,
        life_object.user_id,
        life_object.title,
        life_object.status,
        life_object.created_at,
        life_object.updated_at,
        life_object.description,
        life_object.importance,
        life_object.confidence,
        life_object.source,
    )

    life_object.record_persisted_version(2)

    assert life_object.version == 2
    assert life_object.status is LifeObjectStatus.DRAFT
    assert (
        life_object.id,
        life_object.user_id,
        life_object.title,
        life_object.status,
        life_object.created_at,
        life_object.updated_at,
        life_object.description,
        life_object.importance,
        life_object.confidence,
        life_object.source,
    ) == original_fields


# 验证非法版本不会留下部分修改。
@pytest.mark.parametrize("new_version", [-1, 0, 1, 3, 10])
def test_record_persisted_version_rejects_non_sequential_values(
    new_version: int,
) -> None:
    life_object = make_life_object()

    with pytest.raises(InvalidVersionError, match="exactly one"):
        life_object.record_persisted_version(new_version)

    assert life_object.version == 1
