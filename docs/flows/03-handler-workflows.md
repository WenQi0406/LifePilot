# Flow 03 — Dedicated Handler Workflows

## Principle

五种 Intervention Level 必须进入不同处理链。它们只在输出候选 Change Set 后汇合到确定性校验层。

```mermaid
flowchart TD
    A[Intervention Policy Router] --> N[NONE Handler]
    A --> R[Reminder Handler]
    A --> S[Simple Task Handler]
    A --> P[Preparation Planner]
    A --> W[Workflow Orchestrator]
    N --> C[Change Set / End]
    R --> C
    S --> C
    P --> C
    W --> C
    C --> V[Deterministic Validation]
```

## NONE Handler

```text
评估是否值得保存 → Store only / Ignore → 结束
```

输出不包含 Task 或 Plan。

## Reminder Handler

```text
区分 event_date 与 task_deadline
→ 计算提醒时间、时区、提前量和重复规则
→ 确定 Attention Level
→ 生成 Reminder Change Set
```

## Simple Task Handler

```text
生成单一 Task
→ 提取 due_at、duration、priority
→ 应用直接 Hard/Soft Constraint
→ 生成 Task Change Set
```

如模型认为需要多个任务，应返回 Router 重新判断，而不是在 Handler 内静默扩张。

## Preparation Planner

```text
识别准备需求
→ 生成一个 Plan 与多个 Tasks
→ 建立 Dependency 与 Constraint
→ 安排准备时间
→ 生成 Preparation Change Set
```

计划围绕一个 Event 或 Commitment，有清晰终点。

## Workflow Orchestrator

```text
定义 Goal 成功标准
→ 生成 Plan 和 Milestones
→ 生成 Tasks 与 Routines
→ 建立跨阶段 Dependency/Constraint
→ 定义 Progress、Review Checkpoint、Condition、Monitor Policy
→ 生成 Workflow Change Set
```

## Output contracts

| Handler | 必需输出 |
| --- | --- |
| NONE | store recommendation 或 ignore reason |
| Reminder | Reminder、Attention candidate |
| Simple Task | 单个 Task、直接约束 |
| Preparation | Plan、Tasks、Dependencies、Constraints |
| Full Workflow | Plan、Milestones、Tasks、Routines、Monitor policy |

## Alpha 0 implementation boundary

当前 Alpha 0 定义 `STORE_RECOMMENDATION` 与 `IGNORE` 两种 NONE Handler 结果。保存建议必须携带 draft Event 候选，忽略结果只携带结束原因且不得夹带待保存候选；两种结果都必须提供非空解释。

`handle_alpha0_none` 只接受 `NONE` 路由和 draft Event，并固定返回保存建议。它不会激活或持久化 Event，也不会生成 Task、Plan、Reminder 或外部 Action。`IGNORE` 结果用于固定接口边界，但尚未定义自动忽略明确 Event 输入的产品策略。

Alpha 0 的 Handler Registry 只注册 `NONE → handle_alpha0_none`。其他四种级别尚未实现，查询这些级别必须报告 Handler 配置缺失，不能自动降级到 NONE 或换用其他处理器。Registry 只解析固定映射，不执行 Handler、不修改候选，也不负责持久化。

Handler 执行后，Alpha 0 使用独立输出范围检查确认 `NONE` 路由只返回精确的 `NoneHandlerResult`。Task、Plan、任意其他对象，以及通过子类附加越级字段的结果都必须拒绝；合法保存建议或忽略结果保持原对象继续后续流程。该检查不替代 Event 接纳校验，也不执行激活或保存。

Alpha 0 当前由 `process_alpha0_event_candidate` 串联内存用例。对象识别得到 `DUPLICATE` 或 `NEEDS_CLARIFICATION` 时立即返回；只有 `NEW` 才按 Router → Registry → Handler → 输出范围检查 → Event 接纳校验 → domain 激活的顺序继续。Handler 的 `IGNORE` 和接纳的 `REJECTED` 也会在各自边界结束，不读取激活时间。

统一处理结果使用 `ACTIVATED`、`DUPLICATE`、`NEEDS_CLARIFICATION`、`IGNORED` 和 `REJECTED` 区分预期业务分支，并约束 Event 与匹配对象 ID 的合法组合。匹配查询、Handler 配置、Clock 或领域错误仍作为系统失败向上传播，不能包装成合法业务结果。`ACTIVATED` 仅表示内存领域对象已转换为 active，不表示 Repository 保存或事务提交成功。
