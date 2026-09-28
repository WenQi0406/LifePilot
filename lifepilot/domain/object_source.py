from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class SourceKind(StrEnum):
    USER_INPUT = "user_input"
    SYSTEM_GENERATED = "system_generated"


@dataclass(frozen=True)
class ObjectSource:
    kind: SourceKind
    input_record_id: UUID | None = None
