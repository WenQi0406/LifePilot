from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from lifepilot.domain.object_source import ObjectSource, SourceKind


@pytest.mark.parametrize("kind", [SourceKind.USER_INPUT, SourceKind.SYSTEM_GENERATED])
def test_source_preserves_kind_and_defaults_record_id_to_none(kind: SourceKind) -> None:
    source = ObjectSource(kind=kind)

    assert source.kind is kind
    assert source.input_record_id is None


@pytest.mark.parametrize("kind", [SourceKind.USER_INPUT, SourceKind.SYSTEM_GENERATED])
def test_source_preserves_input_record_id(kind: SourceKind) -> None:
    record_id = uuid4()

    source = ObjectSource(kind=kind, input_record_id=record_id)

    assert source.kind is kind
    assert source.input_record_id == record_id


@pytest.mark.parametrize(
    ("attribute", "replacement"),
    [("kind", SourceKind.SYSTEM_GENERATED), ("input_record_id", uuid4())],
)
def test_source_rejects_field_assignment(attribute: str, replacement: object) -> None:
    record_id = uuid4()
    source = ObjectSource(kind=SourceKind.USER_INPUT, input_record_id=record_id)

    with pytest.raises(FrozenInstanceError):
        setattr(source, attribute, replacement)

    assert source.kind is SourceKind.USER_INPUT
    assert source.input_record_id == record_id
