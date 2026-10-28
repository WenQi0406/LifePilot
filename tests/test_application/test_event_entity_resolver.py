from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

import pytest

from lifepilot.application.entity_resolution import (
    EntityResolutionOutcome,
    resolve_event_candidate,
)
from lifepilot.domain.event import DatePrecision, Event
from lifepilot.domain.object_source import ObjectSource, SourceKind

USER_ID = UUID("81676b1a-b9ca-4237-9e17-59e934b363c5")
CANDIDATE_ID = UUID("84053af4-d744-45bf-befa-91b4382b8a6f")
INPUT_RECORD_ID = UUID("c1682960-72aa-4211-9524-14b5fdcab458")
EXISTING_EVENT_ID = UUID("1cd7d0ab-b177-42f7-b84d-f13e4874371a")
SECOND_EVENT_ID = UUID("348ea165-8507-45e7-8149-4a2c36cc73ad")
CREATED_AT = datetime(2026, 10, 28, 8, 0, tzinfo=UTC)


@dataclass
class FakeEventMatchFinder:
    input_record_match: UUID | None = None
    title_matches: tuple[UUID, ...] = ()
    fail_input_record_lookup: bool = False
    fail_title_lookup: bool = False
    input_record_queries: list[tuple[UUID, UUID]] = field(default_factory=list)
    title_queries: list[tuple[UUID, str]] = field(default_factory=list)

    # 记录可信输入记录查询，并按测试场景返回匹配或故障。
    def find_by_input_record_id(
        self,
        *,
        user_id: UUID,
        input_record_id: UUID,
    ) -> UUID | None:
        self.input_record_queries.append((user_id, input_record_id))
        if self.fail_input_record_lookup:
            raise RuntimeError("input record lookup failed")
        return self.input_record_match

    # 记录同标题查询，并按测试场景返回潜在匹配或故障。
    def find_by_title(self, *, user_id: UUID, title: str) -> tuple[UUID, ...]:
        self.title_queries.append((user_id, title))
        if self.fail_title_lookup:
            raise RuntimeError("title lookup failed")
        return self.title_matches


# 构造只包含当前 Alpha 0 所需字段的 Event 候选。
def make_candidate(*, input_record_id: UUID | None = INPUT_RECORD_ID) -> Event:
    return Event(
        date_precision=DatePrecision.UNKNOWN,
        object_id=CANDIDATE_ID,
        user_id=USER_ID,
        title="Project review",
        created_at=CREATED_AT,
        source=ObjectSource(
            kind=SourceKind.USER_INPUT,
            input_record_id=input_record_id,
        ),
    )


# 验证可信输入记录命中时优先判定明确重复，并跳过标题查询。
def test_trusted_input_record_match_returns_duplicate() -> None:
    finder = FakeEventMatchFinder(
        input_record_match=EXISTING_EVENT_ID,
        title_matches=(SECOND_EVENT_ID,),
    )

    result = resolve_event_candidate(candidate=make_candidate(), match_finder=finder)

    assert result.outcome is EntityResolutionOutcome.DUPLICATE
    assert result.matched_object_id == EXISTING_EVENT_ID
    assert finder.input_record_queries == [(USER_ID, INPUT_RECORD_ID)]
    assert finder.title_queries == []


# 验证可信输入记录未命中后仍会检查同标题潜在对象。
def test_missing_input_record_match_falls_back_to_title_lookup() -> None:
    finder = FakeEventMatchFinder(title_matches=(EXISTING_EVENT_ID,))

    result = resolve_event_candidate(candidate=make_candidate(), match_finder=finder)

    assert result.outcome is EntityResolutionOutcome.NEEDS_CLARIFICATION
    assert result.matched_object_id == EXISTING_EVENT_ID
    assert finder.input_record_queries == [(USER_ID, INPUT_RECORD_ID)]
    assert finder.title_queries == [(USER_ID, "Project review")]


# 验证没有输入记录时直接使用可信用户和领域标题查询潜在对象。
def test_candidate_without_input_record_uses_title_lookup() -> None:
    finder = FakeEventMatchFinder(title_matches=(EXISTING_EVENT_ID,))

    result = resolve_event_candidate(
        candidate=make_candidate(input_record_id=None),
        match_finder=finder,
    )

    assert result.outcome is EntityResolutionOutcome.NEEDS_CLARIFICATION
    assert finder.input_record_queries == []
    assert finder.title_queries == [(USER_ID, "Project review")]


# 验证多个同标题对象会请求澄清，而不会任意选择其中一个。
def test_multiple_title_matches_do_not_select_an_object() -> None:
    finder = FakeEventMatchFinder(
        title_matches=(EXISTING_EVENT_ID, SECOND_EVENT_ID),
    )

    result = resolve_event_candidate(
        candidate=make_candidate(input_record_id=None),
        match_finder=finder,
    )

    assert result.outcome is EntityResolutionOutcome.NEEDS_CLARIFICATION
    assert result.matched_object_id is None


# 验证没有任何匹配证据时才允许进入新建分支。
def test_no_match_returns_new() -> None:
    finder = FakeEventMatchFinder()

    result = resolve_event_candidate(candidate=make_candidate(), match_finder=finder)

    assert result.outcome is EntityResolutionOutcome.NEW
    assert result.matched_object_id is None


@pytest.mark.parametrize(
    ("finder", "input_record_id", "message"),
    [
        (
            FakeEventMatchFinder(fail_input_record_lookup=True),
            INPUT_RECORD_ID,
            "input record lookup failed",
        ),
        (
            FakeEventMatchFinder(fail_title_lookup=True),
            None,
            "title lookup failed",
        ),
    ],
)
# 验证匹配能力故障会向上传播，不能被误报为新对象。
def test_match_finder_failure_is_not_reported_as_new(
    finder: FakeEventMatchFinder,
    input_record_id: UUID | None,
    message: str,
) -> None:
    with pytest.raises(RuntimeError, match=message):
        resolve_event_candidate(
            candidate=make_candidate(input_record_id=input_record_id),
            match_finder=finder,
        )
