from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from lifepilot.domain.errors import InvalidTimestampError, InvalidTitleError
from lifepilot.domain.life_object import LifeObject, LifeObjectStatus

CREATED_AT = datetime(2026, 10, 1, 8, 0, tzinfo=UTC)
UPDATED_AT = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)


def test_life_object_preserves_identity_and_trims_title() -> None:
    object_id = uuid4()
    user_id = uuid4()

    life_object = LifeObject(
        object_id=object_id, user_id=user_id, title="  Trip  ", created_at=CREATED_AT
    )

    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.title == "Trip"
    assert life_object.status is LifeObjectStatus.DRAFT
    assert life_object.created_at == CREATED_AT
    assert life_object.updated_at == CREATED_AT
    assert life_object.created_at.tzinfo is UTC
    assert life_object.updated_at.tzinfo is UTC
    assert life_object.version == 1


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_life_object_rejects_blank_title(title: str) -> None:
    with pytest.raises(InvalidTitleError, match="Title must not be empty"):
        LifeObject(
            object_id=uuid4(), user_id=uuid4(), title=title, created_at=CREATED_AT
        )


def test_rename_updates_original_object_without_changing_identity() -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(
        object_id=object_id, user_id=user_id, title="Trip", created_at=CREATED_AT
    )
    original = life_object

    life_object.rename("  Wedding  ", updated_at=UPDATED_AT)

    assert original.title == "Wedding"
    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.created_at == CREATED_AT
    assert life_object.updated_at == UPDATED_AT
    assert life_object.status is LifeObjectStatus.DRAFT
    assert life_object.version == 1


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_invalid_rename_preserves_original_values(title: str) -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(
        object_id=object_id, user_id=user_id, title="Trip", created_at=CREATED_AT
    )

    with pytest.raises(InvalidTitleError):
        life_object.rename(title, updated_at=UPDATED_AT)

    assert life_object.title == "Trip"
    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.created_at == CREATED_AT
    assert life_object.updated_at == CREATED_AT
    assert life_object.status is LifeObjectStatus.DRAFT
    assert life_object.version == 1


@pytest.mark.parametrize(
    ("attribute", "replacement"),
    [
        ("id", uuid4()),
        ("user_id", uuid4()),
        ("title", "Wedding"),
        ("status", LifeObjectStatus.ACTIVE),
        ("created_at", UPDATED_AT),
        ("updated_at", UPDATED_AT),
        ("version", 2),
    ],
)
def test_public_properties_reject_direct_assignment(
    attribute: str, replacement: object
) -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(
        object_id=object_id, user_id=user_id, title="Trip", created_at=CREATED_AT
    )

    with pytest.raises(AttributeError):
        setattr(life_object, attribute, replacement)

    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.title == "Trip"
    assert life_object.status is LifeObjectStatus.DRAFT
    assert life_object.created_at == CREATED_AT
    assert life_object.updated_at == CREATED_AT
    assert life_object.version == 1


def test_creation_normalizes_timestamp_to_utc() -> None:
    local_time = datetime(2026, 10, 1, 16, 0, tzinfo=timezone(timedelta(hours=8)))

    life_object = LifeObject(
        object_id=uuid4(), user_id=uuid4(), title="Trip", created_at=local_time
    )

    assert life_object.created_at == CREATED_AT
    assert life_object.updated_at == CREATED_AT
    assert life_object.created_at.tzinfo is UTC
    assert life_object.updated_at.tzinfo is UTC


def test_creation_rejects_timestamp_without_timezone() -> None:
    with pytest.raises(InvalidTimestampError, match="timezone"):
        LifeObject(
            object_id=uuid4(),
            user_id=uuid4(),
            title="Trip",
            created_at=datetime(2026, 10, 1, 8, 0),
        )


def test_rename_normalizes_timestamp_to_utc() -> None:
    life_object = LifeObject(
        object_id=uuid4(), user_id=uuid4(), title="Trip", created_at=CREATED_AT
    )
    local_time = datetime(2026, 10, 1, 17, 0, tzinfo=timezone(timedelta(hours=8)))

    life_object.rename("Wedding", updated_at=local_time)

    assert life_object.updated_at == UPDATED_AT
    assert life_object.updated_at.tzinfo is UTC
    assert life_object.created_at == CREATED_AT


def test_invalid_rename_timestamp_preserves_original_values() -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(
        object_id=object_id, user_id=user_id, title="Trip", created_at=CREATED_AT
    )

    with pytest.raises(InvalidTimestampError, match="timezone"):
        life_object.rename("Wedding", updated_at=datetime(2026, 10, 1, 9, 0))

    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.title == "Trip"
    assert life_object.status is LifeObjectStatus.DRAFT
    assert life_object.created_at == CREATED_AT
    assert life_object.updated_at == CREATED_AT
    assert life_object.version == 1
