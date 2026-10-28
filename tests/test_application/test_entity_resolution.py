from uuid import UUID

import pytest

from lifepilot.application.entity_resolution import (
    EntityResolutionOutcome,
    EntityResolutionResult,
)

MATCHED_OBJECT_ID = UUID("f29bb2d8-625d-4873-82af-f3500431e374")


# 验证对象识别结果只暴露 Alpha 0 当前需要的三个稳定分支。
def test_entity_resolution_outcomes_are_stable() -> None:
    assert {outcome.name: outcome.value for outcome in EntityResolutionOutcome} == {
        "NEW": "new",
        "DUPLICATE": "duplicate",
        "NEEDS_CLARIFICATION": "needs_clarification",
    }


# 验证新对象结果不引用已有对象，并保留可解释原因。
def test_new_result_has_no_matched_object() -> None:
    result = EntityResolutionResult(
        outcome=EntityResolutionOutcome.NEW,
        reason="No existing Event has matching identity evidence",
    )

    assert result.matched_object_id is None
    assert result.reason == "No existing Event has matching identity evidence"


# 验证明确定义为重复时必须指出已有对象。
def test_duplicate_result_references_existing_object() -> None:
    result = EntityResolutionResult(
        outcome=EntityResolutionOutcome.DUPLICATE,
        reason="The trusted input record is already linked to an Event",
        matched_object_id=MATCHED_OBJECT_ID,
    )

    assert result.matched_object_id == MATCHED_OBJECT_ID


# 验证潜在重复可以保留候选对象，但不能伪装成明确重复。
def test_clarification_result_can_reference_potential_match() -> None:
    result = EntityResolutionResult(
        outcome=EntityResolutionOutcome.NEEDS_CLARIFICATION,
        reason="The title matches an existing Event without identity evidence",
        matched_object_id=MATCHED_OBJECT_ID,
    )

    assert result.outcome is EntityResolutionOutcome.NEEDS_CLARIFICATION
    assert result.matched_object_id == MATCHED_OBJECT_ID


@pytest.mark.parametrize(
    ("outcome", "matched_object_id", "message"),
    [
        (
            EntityResolutionOutcome.NEW,
            MATCHED_OBJECT_ID,
            "New entity resolution must not reference an existing object",
        ),
        (
            EntityResolutionOutcome.DUPLICATE,
            None,
            "Duplicate entity resolution requires a matched object",
        ),
    ],
)
# 验证结果类型拒绝互相矛盾的分支和匹配对象组合。
def test_result_rejects_inconsistent_matched_object(
    outcome: EntityResolutionOutcome,
    matched_object_id: UUID | None,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        EntityResolutionResult(
            outcome=outcome,
            reason="Identity evidence was evaluated",
            matched_object_id=matched_object_id,
        )


@pytest.mark.parametrize("reason", ["", "   ", "\t\n"])
# 验证每个对象识别结果都必须提供可解释原因。
def test_result_rejects_blank_reason(reason: str) -> None:
    with pytest.raises(ValueError, match="reason must not be blank"):
        EntityResolutionResult(
            outcome=EntityResolutionOutcome.NEW,
            reason=reason,
        )
