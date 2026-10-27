# LifePilot Domain Model

## 1. Aggregate overview

```mermaid
flowchart TD
    U[User] --> L[LifeObject]
    L --> E[Event]
    L --> C[Commitment]
    L --> G[Goal]
    L --> R[Routine]
    L --> P[Plan]
    P --> M[Milestone]
    P --> PV[PlanVersion]
    PV --> VT[版本任务安排]
    VT --> T[Task]
    T --> D[Dependency]
    L --> N[Constraint]
    L --> RM[Reminder]
    L --> A[Action]
    L --> MO[Monitor]
```

## 2. LifeObject

共同字段：

```text
id, user_id, type, title, description, status,
importance, source, confidence,
created_at, updated_at, version
```

建议状态：

```text
draft, active, completed, cancelled, archived
```

### Draft and active semantics

- draft：尚未正式接纳的候选生活对象。
- active：对象本身已完成当前所需的适用校验、没有阻止其成立的未决取舍，已被系统正式接纳并管理。

新对象先构造为 draft；符合接纳条件后转为 active 并正式保存。模糊日期本身不阻止接纳，应保留日期精度，需要精确时间的后续操作另行澄清。active 不表示关联准备计划已全部确定，也不表示外部 Action 已批准或执行。

当前领域实现提供严格的 `draft → active` 转换：只有 draft 可以激活，重复激活会被拒绝；成功转换更新 UTC `updated_at`，但不提前增加持久化 `version`。是否满足接纳条件仍由 application 在完成适用校验和必要用户决定后判断。其他状态转换尚未实现。

若新对象本身仍需用户决定才能成立，只保存候选快照和决策记录，不作为正式 active 对象保存。已有对象的修改待确认时，原对象保持原值和状态。

对象本身与关联计划只有在能够独立成立、各自通过适用校验时，才允许作为独立变更单元处理。必须共同成立的修改仍一起校验和提交，不得从同一不可分割 Change Set 中任意保存一部分。

### Version semantics

新建 LifeObject 的 `version` 从 1 开始。领域字段修改本身不推进版本；Repository 使用读取时的版本执行数据库原子更新，更新成功后再通知领域对象把内存版本从 N 连续推进到 N+1。不得跳号、倒退或重复记录同一版本。若事务最终提交失败，当前 Unit of Work 中已经改动的对象不得继续使用，下一次处理须从数据库重新读取。

## 3. Subtypes

### Event

强调某个时间发生：`start_time`、`end_time`、`date_precision`、`location`、`timezone`。

### Commitment

强调截止前必须完成：`deadline`、`preferred_completion_at`、`consequence`。

### Goal

强调未来状态：`target_date`、`success_criteria`、`progress`、`priority`。

### Routine

强调周期：`frequency`、`interval`、`last_completed_at`、`next_due_at`。

## 4. Planning entities

### Plan

```text
id, life_object_id, status, current_version_id,
created_at, updated_at
```

### PlanVersion

```text
id, plan_id, version_number, supersedes_version_id,
change_reason, generated_by, created_at
```

不得静默覆盖旧版本。

PlanVersion 记录正式采用的方案版本。生成、修订或等待用户决定期间，内容保存为候选记录，不提前创建正式 PlanVersion，也不切换 Plan.current_version_id。确定采用且完成适用校验和必要用户决定后，由程序创建新 PlanVersion，记录 supersedes_version_id 与 change_reason，并将版本内容和当前版本指针在同一事务中保存。

未采用候选仍通过候选记录追踪。旧版本保留；当前版本指针未切换不代表旧内容在条件变化后仍可执行，必须继续遵守影响评估和权限规则。正式版本采用不等于外部 Action 已执行，其审批仍按权限流程独立校验。

### Milestone

```text
id, plan_version_id, title, target_date,
success_criteria, status, order
```

### Task

```text
id, life_object_id,
title, description, status, priority,
due_at, scheduled_start, scheduled_end,
estimated_duration_minutes, source,
created_at, updated_at
```

Task 状态：

```text
pending, scheduled, in_progress, completed,
cancelled, blocked
```

Task 保留稳定身份与当前执行状态，不再用单个 plan_version_id 表达其版本归属。现有内容和时间字段表示当前任务信息；历史安排由下述版本记录保留。Simple Task 等不属于 Plan 的任务仍可独立存在。

### Version task arrangement

每个正式 PlanVersion 通过独立的版本任务安排记录引用 Task，保存该版的任务内容、时间安排与依赖快照。同一个 Task 可以被不同版本引用；任务后来更新不能改写旧版本安排。该记录的正式名称、详细字段及表结构待数据库设计确定。

重规划时，同一项工作尽量沿用 Task ID。已完成任务保留完成状态，成果仍适用时直接使用；尚未开始且工作内容未变时可调整安排。工作实质改变时创建新 Task 并记录替代关系；不再需要的任务按状态规则取消而不删除。进行中的任务不得被重规划自动取消或大幅改变，影响当前工作时请求用户决定。

旧版安排快照不等同于任务执行状态历史。当前执行状态由 Task 管理，不为每个版本复制一个待办或重置完成状态。具体替代关系字段、任务复用判断和状态审计结构仍待细化。

### Dependency

```text
id, predecessor_task_id, successor_task_id, type
```

V0.1 只要求 finish-to-start；依赖图必须为 DAG。

各计划版本须保留自身依赖快照，不因当前依赖修改而覆盖旧图。Dependency 与版本任务安排的具体关联方式待数据库设计确定；不能把多个历史版本的依赖混成当前执行图。

### Constraint

```text
id, owner_type, owner_id, kind,
constraint_type, expression, source
```

`constraint_type`：`HARD` 或 `SOFT`。

## 5. Decision entities

### InterventionDecision

```text
life_object_id
level: NONE | REMINDER | SIMPLE_TASK |
       PREPARATION_PLAN | FULL_WORKFLOW
reason
confidence
assessment_snapshot
previous_level
assessed_at
```

### AttentionDecision

```text
subject_type, subject_id,
level: CRITICAL | IMPORTANT | NORMAL | BACKGROUND,
reason, valid_until, assessed_at
```

Attention 是呈现强度，不等同于对象优先级。

## 6. Change Set

Handler 不直接写库，而是输出候选 `ChangeSet`：

```text
id, source_object_id, intervention_level,
creates[], updates[], cancellations[],
suggested_actions[], validation_status
```

允许将尚未完成校验的候选内容作为候选快照和用户决策记录持久化，用于恢复流程；这不等于应用变更，不得使候选生效到正式业务对象，也不得据此形成可执行 Action。

Change Set 只有通过确定性校验后才能应用到正式业务对象或进入后续外部 Action 权限流程。用户回复后必须基于最新数据重新校验；用户取舍不替代外部写操作的审批。

## 7. Permission and Action

权限类别：

```text
LEVEL_0_READ
LEVEL_1_SUGGEST
LEVEL_2_DRAFT
LEVEL_3_EXPLICIT_APPROVAL
```

只有会产生写入或外部副作用的操作进入完整 Action 状态机。

Action 状态：

```text
PROPOSED
AWAITING_APPROVAL
APPROVED
EXECUTING
COMPLETED
FAILED
REJECTED
CANCELLED
EXPIRED
OBSOLETE
UNKNOWN
```

核心字段：

```text
id, type, parameters, parameter_hash,
risk_level, approval_required, status,
idempotency_key, proposed_at, approved_at,
executed_at, external_resource_id,
failure_reason
```

## 8. Monitoring

### Monitor

```text
id, life_object_id, monitor_type, data_source,
check_frequency, status, last_checked_at,
next_check_at, expires_at, cooldown_until
```

### Condition

```text
id, monitor_id, expression, previous_value,
current_value, last_changed_at
```

### Trigger

```text
id, monitor_id, condition_id, action_type,
attention_level, last_triggered_at, fingerprint
```

Monitor 状态：

```text
active, paused, completed, cancelled, expired, failed
```

## 9. Memory

- Profile Memory：稳定资料。
- Preference Memory：经用户确认的长期偏好。
- Context Memory：有过期时间的短期状态。
- History：已发生的事件、决策、计划和任务。

未经用户确认，不把推断出的长期偏好写入 Preference Memory。
