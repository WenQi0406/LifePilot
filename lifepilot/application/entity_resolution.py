from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from lifepilot.application.ports.event_match_finder import EventMatchFinder
from lifepilot.domain.event import Event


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


# 根据同用户的确定性匹配证据，保守判断 Event 候选的对象识别结果。
def resolve_event_candidate(
    *,
    candidate: Event,
    match_finder: EventMatchFinder,
) -> EntityResolutionResult:
    input_record_id = candidate.source.input_record_id
    if input_record_id is not None:
        # 可信输入记录属于身份级证据；命中后返回已有 Event，并停止标题匹配。
        matched_object_id = match_finder.find_by_input_record_id(
            user_id=candidate.user_id,
            input_record_id=input_record_id,
        )
        if matched_object_id is not None:
            return EntityResolutionResult(
                outcome=EntityResolutionOutcome.DUPLICATE,
                reason="The trusted input record is already linked to an Event",
                matched_object_id=matched_object_id,
            )

    # 输入记录缺失或未命中时，再按标题寻找潜在重复；同标题不能证明是同一 Event。
    title_matches = match_finder.find_by_title(
        user_id=candidate.user_id,
        title=candidate.title,
    )
    if title_matches:
        # 单个候选可供后续澄清；多个候选时不任意挑选其中一个。
        matched_object_id = title_matches[0] if len(title_matches) == 1 else None
        return EntityResolutionResult(
            outcome=EntityResolutionOutcome.NEEDS_CLARIFICATION,
            reason="The title matches existing Events without identity evidence",
            matched_object_id=matched_object_id,
        )

    # 所有当前可用证据都未命中时，才允许进入新建分支。
    return EntityResolutionResult(
        outcome=EntityResolutionOutcome.NEW,
        reason="No existing Event has matching identity evidence",
    )
