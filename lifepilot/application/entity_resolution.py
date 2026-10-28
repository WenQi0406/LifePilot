from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class EntityResolutionOutcome(StrEnum):
    NEW = "new"
    DUPLICATE = "duplicate"
    NEEDS_CLARIFICATION = "needs_clarification"


@dataclass(frozen=True)
class EntityResolutionResult:
    outcome: EntityResolutionOutcome
    reason: str
    matched_object_id: UUID | None = None

    # 保证对象识别结果携带解释，并保持结果与匹配对象之间的一致性。
    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Entity resolution reason must not be blank")

        if (
            self.outcome is EntityResolutionOutcome.NEW
            and self.matched_object_id is not None
        ):
            raise ValueError(
                "New entity resolution must not reference an existing object"
            )

        if (
            self.outcome is EntityResolutionOutcome.DUPLICATE
            and self.matched_object_id is None
        ):
            raise ValueError("Duplicate entity resolution requires a matched object")
