from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from lifepilot.api.schemas.event import EventCreateRequest, EventView, to_event_view
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 8, 8, tzinfo=UTC)


# 验证当前最小创建请求只保留已确认的 title 字段。
def test_event_create_request_accepts_title() -> None:
    request = EventCreateRequest.model_validate({"title": "Project review"})

    assert request.title == "Project review"
    assert request.model_dump() == {"title": "Project review"}


# 验证创建请求缺少唯一已确认字段时立即拒绝。
def test_event_create_request_requires_title() -> None:
    with pytest.raises(ValidationError) as exc_info:
        EventCreateRequest.model_validate({})

    assert exc_info.value.errors()[0]["type"] == "missing"
    assert exc_info.value.errors()[0]["loc"] == ("title",)


# 验证 title 使用严格字符串类型，不接受数字等隐式转换。
def test_event_create_request_rejects_non_string_title() -> None:
    with pytest.raises(ValidationError) as exc_info:
        EventCreateRequest.model_validate({"title": 42})

    assert exc_info.value.errors()[0]["type"] == "string_type"
    assert exc_info.value.errors()[0]["loc"] == ("title",)


# 验证系统字段、未确认字段和未知字段都不会被静默忽略。
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", str(uuid4())),
        ("user_id", str(uuid4())),
        ("status", "active"),
        ("created_at", "2026-10-27T08:00:00Z"),
        ("updated_at", "2026-10-27T08:00:00Z"),
        ("description", "Not confirmed in the request contract yet"),
        ("unknown_field", "unexpected"),
    ],
)
def test_event_create_request_rejects_extra_fields(
    field: str,
    value: str,
) -> None:
    with pytest.raises(ValidationError) as exc_info:
        EventCreateRequest.model_validate(
            {
                "title": "Project review",
                field: value,
            }
        )

    assert exc_info.value.errors()[0]["type"] == "extra_forbidden"
    assert exc_info.value.errors()[0]["loc"] == (field,)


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
