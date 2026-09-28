from collections.abc import Callable
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from inspect import signature
from uuid import uuid4

import pytest

from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import LifeObject
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 1, 8, tzinfo=UTC)
SourceFactory = Callable[[ObjectSource], LifeObject]


@pytest.fixture(params=["life_object", "event"])
def make_object(request: pytest.FixtureRequest) -> SourceFactory:
    def create(source: ObjectSource) -> LifeObject:
        if request.param == "event":
            return Event(
                date_precision=DatePrecision.UNKNOWN,
                object_id=uuid4(),
                user_id=uuid4(),
                title="Meeting",
                created_at=CREATED_AT,
                source=source,
            )
        return LifeObject(
            object_id=uuid4(),
            user_id=uuid4(),
            title="Meeting",
            created_at=CREATED_AT,
            source=source,
        )

    return create


@pytest.mark.parametrize("kind", [SourceKind.USER_INPUT, SourceKind.SYSTEM_GENERATED])
@pytest.mark.parametrize("has_record_id", [False, True])
def test_source_is_preserved(
    make_object: SourceFactory, kind: SourceKind, has_record_id: bool
) -> None:
    record_id = uuid4() if has_record_id else None
    source = ObjectSource(kind=kind, input_record_id=record_id)
    obj = make_object(source)
    assert obj.source == source
    assert obj.source.kind is kind
    assert obj.source.input_record_id == record_id


@pytest.mark.parametrize("constructor", [LifeObject, Event])
def test_source_is_a_required_constructor_argument(
    constructor: type[LifeObject],
) -> None:
    # Bind checks the public call signature without using invalid typed calls.
    with pytest.raises(TypeError, match="source"):
        signature(constructor).bind(
            object_id=uuid4(),
            user_id=uuid4(),
            title="Meeting",
            created_at=CREATED_AT,
            **(
                {"date_precision": DatePrecision.UNKNOWN}
                if constructor is Event
                else {}
            ),
        )


def test_source_cannot_be_replaced(make_object: SourceFactory) -> None:
    original = ObjectSource(kind=SourceKind.USER_INPUT, input_record_id=uuid4())
    obj = make_object(original)
    with pytest.raises(AttributeError):
        setattr(obj, "source", ObjectSource(kind=SourceKind.SYSTEM_GENERATED))
    assert obj.source == original


@pytest.mark.parametrize(
    ("attribute", "replacement"),
    [("kind", SourceKind.SYSTEM_GENERATED), ("input_record_id", uuid4())],
)
def test_nested_source_fields_remain_frozen(
    make_object: SourceFactory, attribute: str, replacement: object
) -> None:
    original = ObjectSource(kind=SourceKind.USER_INPUT, input_record_id=uuid4())
    obj = make_object(original)
    with pytest.raises(FrozenInstanceError):
        setattr(obj.source, attribute, replacement)
    assert obj.source.kind is SourceKind.USER_INPUT
    assert obj.source.input_record_id == original.input_record_id


def test_rename_preserves_source(make_object: SourceFactory) -> None:
    source = ObjectSource(kind=SourceKind.USER_INPUT, input_record_id=uuid4())
    obj = make_object(source)
    obj.rename("Team meeting", updated_at=CREATED_AT + timedelta(hours=1))
    assert obj.title == "Team meeting"
    assert obj.source == source
