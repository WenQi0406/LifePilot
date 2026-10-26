from datetime import UTC, datetime
from uuid import UUID, uuid4

from lifepilot.application.ports.life_object_repository import LifeObjectRepository
from lifepilot.domain.life_object import LifeObject
from lifepilot.domain.object_source import ObjectSource, SourceKind


class FakeLifeObjectRepository:
    def __init__(self) -> None:
        self.objects: dict[tuple[UUID, UUID], LifeObject] = {}
        self.saved_versions: list[tuple[UUID, int]] = []

    def get(self, *, user_id: UUID, object_id: UUID) -> LifeObject | None:
        return self.objects.get((user_id, object_id))

    def add(self, life_object: LifeObject) -> None:
        self.objects[(life_object.user_id, life_object.id)] = life_object

    def save(self, life_object: LifeObject, *, expected_version: int) -> None:
        self.objects[(life_object.user_id, life_object.id)] = life_object
        self.saved_versions.append((life_object.id, expected_version))


def test_fake_repository_matches_application_port() -> None:
    fake = FakeLifeObjectRepository()
    repository: LifeObjectRepository = fake
    life_object = LifeObject(
        object_id=uuid4(),
        user_id=uuid4(),
        title="Project review",
        created_at=datetime(2026, 10, 26, 8, tzinfo=UTC),
        source=ObjectSource(kind=SourceKind.USER_INPUT),
    )

    assert repository.get(user_id=life_object.user_id, object_id=life_object.id) is None

    repository.add(life_object)

    assert (
        repository.get(user_id=life_object.user_id, object_id=life_object.id)
        is life_object
    )

    repository.save(life_object, expected_version=life_object.version)

    assert fake.saved_versions == [(life_object.id, 1)]
