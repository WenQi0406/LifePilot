from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from lifepilot.application.errors import (
    ObjectAlreadyExistsError,
    ObjectNotFoundError,
    VersionConflictError,
)
from lifepilot.application.ports.life_object_repository import LifeObjectRepository
from lifepilot.domain.life_object import LifeObject
from lifepilot.domain.object_source import ObjectSource, SourceKind


class FakeLifeObjectRepository:
    # 初始化内存对象、持久化版本和成功保存记录。
    def __init__(self) -> None:
        self.objects: dict[tuple[UUID, UUID], LifeObject] = {}
        self.object_ids: set[UUID] = set()
        self.persisted_versions: dict[tuple[UUID, UUID], int] = {}
        self.saved_versions: list[tuple[UUID, int]] = []

    # 在指定用户范围内读取对象，不存在时返回 None。
    def get(self, *, user_id: UUID, object_id: UUID) -> LifeObject | None:
        return self.objects.get((user_id, object_id))

    # 新增对象并记录初始版本，重复 ID 不覆盖原对象。
    def add(self, life_object: LifeObject) -> None:
        key = (life_object.user_id, life_object.id)
        if life_object.id in self.object_ids:
            raise ObjectAlreadyExistsError(object_id=life_object.id)

        self.objects[key] = life_object
        self.object_ids.add(life_object.id)
        self.persisted_versions[key] = life_object.version

    # 按持久化版本保存已有对象，全部检查通过后再推进版本。
    def save(self, life_object: LifeObject, *, expected_version: int) -> None:
        key = (life_object.user_id, life_object.id)
        if key not in self.objects:
            raise ObjectNotFoundError(object_id=life_object.id)

        if self.persisted_versions[key] != expected_version:
            raise VersionConflictError(
                object_id=life_object.id,
                expected_version=expected_version,
            )

        life_object.record_persisted_version(expected_version + 1)
        self.objects[key] = life_object
        self.persisted_versions[key] = life_object.version
        self.saved_versions.append((life_object.id, expected_version))


# 创建 Repository 测试使用的最小 LifeObject，并允许复用对象身份。
def make_life_object(
    *,
    object_id: UUID | None = None,
    user_id: UUID | None = None,
    title: str = "Project review",
) -> LifeObject:
    return LifeObject(
        object_id=object_id if object_id is not None else uuid4(),
        user_id=user_id if user_id is not None else uuid4(),
        title=title,
        created_at=datetime(2026, 10, 26, 8, tzinfo=UTC),
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )


# 验证 Fake 满足 Port，并在正常保存后连续推进版本。
def test_fake_repository_matches_application_port() -> None:
    fake = FakeLifeObjectRepository()
    repository: LifeObjectRepository = fake
    life_object = make_life_object()

    assert repository.get(user_id=life_object.user_id, object_id=life_object.id) is None

    repository.add(life_object)

    assert (
        repository.get(user_id=life_object.user_id, object_id=life_object.id)
        is life_object
    )

    repository.save(life_object, expected_version=life_object.version)

    assert life_object.version == 2
    assert fake.persisted_versions[(life_object.user_id, life_object.id)] == 2
    assert fake.saved_versions == [(life_object.id, 1)]


# 验证重复 ID 新增被拒绝，并且原对象不被覆盖。
def test_fake_repository_rejects_duplicate_add() -> None:
    fake = FakeLifeObjectRepository()
    original = make_life_object(title="Original title")
    duplicate = make_life_object(
        object_id=original.id,
        title="Replacement title",
    )
    fake.add(original)

    with pytest.raises(ObjectAlreadyExistsError):
        fake.add(duplicate)

    assert fake.get(user_id=original.user_id, object_id=original.id) is original
    assert fake.persisted_versions[(original.user_id, original.id)] == 1


# 验证保存不存在的对象不会退化为新增操作。
def test_fake_repository_rejects_save_for_missing_object() -> None:
    fake = FakeLifeObjectRepository()
    life_object = make_life_object()

    with pytest.raises(ObjectNotFoundError):
        fake.save(life_object, expected_version=1)

    assert fake.get(user_id=life_object.user_id, object_id=life_object.id) is None
    assert life_object.version == 1
    assert fake.saved_versions == []


# 验证旧版本及其重复提交都不能覆盖已经成功保存的新版本。
def test_fake_repository_rejects_repeated_stale_save() -> None:
    fake = FakeLifeObjectRepository()
    current = make_life_object(title="Current title")
    fake.add(current)
    fake.save(current, expected_version=1)
    stale = make_life_object(
        object_id=current.id,
        user_id=current.user_id,
        title="Stale replacement",
    )

    for _ in range(2):
        with pytest.raises(VersionConflictError):
            fake.save(stale, expected_version=1)

    assert fake.get(user_id=current.user_id, object_id=current.id) is current
    assert current.version == 2
    assert stale.version == 1
    assert fake.saved_versions == [(current.id, 1)]
