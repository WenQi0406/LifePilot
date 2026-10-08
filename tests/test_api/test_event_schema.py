from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from lifepilot.api.schemas.event import EventView, to_event_view
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 8, 8, tzinfo=UTC)


def make_event(*, description: str | None = None) -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(kind=SourceKind.USER_INPUT, input_record_id=uuid4()),
        description=description,
    )


@pytest.mark.parametrize("description", [None, "Review the first API draft"])
def test_event_view_maps_public_fields(description: str | None) -> None:
    event = make_event(description=description)

    view = to_event_view(event)

    assert view.id == event.id
    assert view.type == "event"
    assert view.title == event.title
    assert view.description == description
    assert view.status is LifeObjectStatus.DRAFT


def test_event_view_serializes_to_explicit_json_shape() -> None:
    event = make_event()

    payload = to_event_view(event).model_dump(mode="json")

    assert payload == {
        "id": str(event.id),
        "type": "event",
        "title": "Project review",
        "description": None,
        "status": "draft",
    }
    assert "user_id" not in payload
    assert "source" not in payload
    assert all(not field.startswith("_") for field in payload)


def test_event_view_conversion_does_not_modify_domain_event() -> None:
    event = make_event(description="Original description")
    original_values = (
        event.id,
        event.title,
        event.description,
        event.status,
        event.version,
        event.source,
    )

    to_event_view(event)

    assert (
        event.id,
        event.title,
        event.description,
        event.status,
        event.version,
        event.source,
    ) == original_values


def test_event_view_rejects_non_event_type() -> None:
    with pytest.raises(ValidationError):
        EventView.model_validate(
            {
                "id": UUID("00000000-0000-0000-0000-000000000001"),
                "type": "goal",
                "title": "Project review",
                "description": None,
                "status": LifeObjectStatus.DRAFT,
            }
        )
