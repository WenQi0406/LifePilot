from lifepilot.domain.intervention import InterventionLevel


# 验证介入级别只包含五个固定成员，并保持稳定的字符串值。
def test_intervention_level_has_expected_members_and_values() -> None:
    expected = {
        "NONE": "none",
        "REMINDER": "reminder",
        "SIMPLE_TASK": "simple_task",
        "PREPARATION_PLAN": "preparation_plan",
        "FULL_WORKFLOW": "full_workflow",
    }

    actual = {level.name: level.value for level in InterventionLevel}

    assert actual == expected


# 验证介入级别成员可以作为字符串契约使用。
def test_intervention_level_members_are_strings() -> None:
    assert all(isinstance(level, str) for level in InterventionLevel)
