from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from lifepilot.domain.errors import InvalidConfidenceError
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.life_object import Importance, LifeObject, LifeObjectStatus
from lifepilot.domain.object_source import ObjectSource, SourceKind

CREATED_AT = datetime(2026, 10, 1, 8, tzinfo=UTC)
MetadataFactory = Callable[[Importance | None, float | None], LifeObject]


@pytest.fixture(params=["life_object", "event"])
def make_object(request: pytest.FixtureRequest) -> MetadataFactory:
    def create(importance: Importance | None, confidence: float | None) -> LifeObject:
        if request.param == "event":
            return Event(
                source=ObjectSource(kind=SourceKind.USER_INPUT),
                date_precision=DatePrecision.UNKNOWN,
                object_id=uuid4(),
                user_id=uuid4(),
                title="Meeting",
                created_at=CREATED_AT,
                importance=importance,
                confidence=confidence,
            )
        return LifeObject(
            source=ObjectSource(kind=SourceKind.USER_INPUT),
            object_id=uuid4(),
            user_id=uuid4(),
            title="Meeting",
            created_at=CREATED_AT,
            importance=importance,
            confidence=confidence,
        )

    return create


@pytest.mark.parametrize(
    "importance", [None, Importance.LOW, Importance.NORMAL, Importance.HIGH]
)
def test_importance_is_preserved(
    make_object: MetadataFactory, importance: Importance | None
) -> None:
    obj = make_object(importance, None)
    assert obj.importance is importance
    assert obj.confidence is None


@pytest.mark.parametrize("confidence", [None, 0.0, 0.85, 1.0])
def test_valid_confidence_is_preserved(
    make_object: MetadataFactory, confidence: float | None
) -> None:
    obj = make_object(None, confidence)
    assert obj.confidence == confidence
    assert obj.importance is None
    assert obj.status is LifeObjectStatus.DRAFT
    assert obj.version == 1


@pytest.mark.parametrize(
    "confidence",
    [-0.1, 1.1, float("nan"), float("inf"), float("-inf")],
    ids=["negative", "above_one", "nan", "positive_infinity", "negative_infinity"],
)
def test_invalid_confidence_is_rejected(
    make_object: MetadataFactory, confidence: float
) -> None:
    with pytest.raises(InvalidConfidenceError):
        make_object(Importance.HIGH, confidence)


@pytest.mark.parametrize(
    ("attribute", "replacement"),
    [("importance", Importance.LOW), ("confidence", 0.1)],
)
def test_metadata_is_read_only(
    make_object: MetadataFactory, attribute: str, replacement: object
) -> None:
    obj = make_object(Importance.HIGH, 0.85)
    with pytest.raises(AttributeError):
        setattr(obj, attribute, replacement)
    assert obj.importance is Importance.HIGH
    assert obj.confidence == 0.85


def test_rename_preserves_metadata(make_object: MetadataFactory) -> None:
    obj = make_object(Importance.HIGH, 0.85)
    obj.rename("Team meeting", updated_at=CREATED_AT + timedelta(hours=1))
    assert obj.title == "Team meeting"
    assert obj.importance is Importance.HIGH
    assert obj.confidence == 0.85


def test_omitted_metadata_defaults_to_none() -> None:
    base = LifeObject(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
    )
    event = Event(
        source=ObjectSource(kind=SourceKind.USER_INPUT),
        date_precision=DatePrecision.UNKNOWN,
        object_id=uuid4(),
        user_id=uuid4(),
        title="Meeting",
        created_at=CREATED_AT,
    )
    for obj in (base, event):
        assert obj.importance is None
        assert obj.confidence is None
