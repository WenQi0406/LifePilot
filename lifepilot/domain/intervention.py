from enum import StrEnum


class InterventionLevel(StrEnum):
    NONE = "none"
    REMINDER = "reminder"
    SIMPLE_TASK = "simple_task"
    PREPARATION_PLAN = "preparation_plan"
    FULL_WORKFLOW = "full_workflow"
