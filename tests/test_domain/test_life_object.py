from uuid import uuid4

import pytest

from lifepilot.domain.errors import InvalidTitleError
from lifepilot.domain.life_object import LifeObject


def test_life_object_preserves_identity_and_trims_title() -> None:
    object_id = uuid4()
    user_id = uuid4()

    life_object = LifeObject(id=object_id, user_id=user_id, title="  Trip  ")

    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.title == "Trip"


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_life_object_rejects_blank_title(title: str) -> None:
    with pytest.raises(InvalidTitleError, match="Title must not be empty"):
        LifeObject(id=uuid4(), user_id=uuid4(), title=title)


def test_rename_updates_original_object_without_changing_identity() -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(id=object_id, user_id=user_id, title="Trip")
    original = life_object

    life_object.rename("  Wedding  ")

    assert original.title == "Wedding"
    assert life_object.id == object_id
    assert life_object.user_id == user_id


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_invalid_rename_preserves_original_values(title: str) -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(id=object_id, user_id=user_id, title="Trip")

    with pytest.raises(InvalidTitleError):
        life_object.rename(title)

    assert life_object.title == "Trip"
    assert life_object.id == object_id
    assert life_object.user_id == user_id


@pytest.mark.parametrize("attribute", ["id", "user_id", "title"])
def test_public_properties_reject_direct_assignment(attribute: str) -> None:
    object_id = uuid4()
    user_id = uuid4()
    life_object = LifeObject(id=object_id, user_id=user_id, title="Trip")
    replacement = "Wedding" if attribute == "title" else uuid4()

    with pytest.raises(AttributeError):
        setattr(life_object, attribute, replacement)

    assert life_object.id == object_id
    assert life_object.user_id == user_id
    assert life_object.title == "Trip"
