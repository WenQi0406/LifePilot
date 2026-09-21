# Flow 06 — Monitor and Adaptation

## Purpose

本流程让 LifePilot 在第一次规划结束后持续观察重要对象，并在时间、状态或上下文变化时安全调整。

## Closed loop

```mermaid
flowchart TD
    A[反馈本轮结果] --> B{对象需要持续跟踪?}
    B -- 否 --> C[结束本轮流程]
    B -- 是 --> D[注册 Monitor / Condition / Trigger]
    D --> E[等待下次检查或事件]
    E --> F{发生有效变化?}
    F -- 否 --> G[更新 last_checked_at 与 next_check_at]
    G --> E
    F -- 是 --> H[去重 冷却 有效性判断]
    H --> I[评估受影响对象]
    I --> J[重新评估 Intervention Level]
    J --> K[Replan: 生成候选方案]
    K --> L[Revalidate]
    L --> M{产生新的外部写 Action?}
    M -- 是 --> N[Reapprove]
    M -- 否 --> O[确定采用: 原子保存新版本及内部变更]
    N --> V[确定采用: 原子保存新版本及相关记录]
    V --> P[Execute]
    O --> Q[反馈变化结果]
    P --> Q
    Q --> R{继续监控?}
    R -- 是 --> D
    R -- 否 --> S[完成 取消或过期 Monitor]
```

## What requires monitoring

| 对象 | 常见条件 |
| --- | --- |
| Goal | 进度、里程碑、复盘时间 |
| Routine | next_due_at |
| Commitment | 截止窗口和完成状态 |
| Event | 时间、取消和关联准备状态 |
| Condition | 价格、天气、回复状态等 |
| Action | awaiting、executing、unknown 等非终态 |

## Change sources

- 时间到达。
- 外部数据变化。
- 用户自然语言更新。
- 内部 Task/Action 状态变化。

## Impact assessment

变化发生后先识别受影响的 Event、Plan、Task、Reminder 和 Action，不允许直接重建全部计划。输出：

```text
affected_objects, severity, urgency,
replan_required, user_decision_required
```

## Dynamic intervention

介入级别可以升级、降级或保持。例如航班原本只需要 REMINDER，取消后可能升级为 PREPARATION_PLAN；求职 Goal 获得 Offer 后可能降级为几个 SIMPLE_TASK。

## Replan rules

- Replan 先生成和保存候选方案；确定采用且完成适用校验与必要用户决定后才创建正式 PlanVersion，记录 supersedes_version_id 和 change_reason。版本内容与 Plan.current_version_id 在同一事务中保存。
- 候选修订、校验失败或等待决定时不切换当前版本，过程由候选记录追踪；正式版本提交失败时不留下部分内容或已切换的指针。
- 旧版本保留不表示其所有任务或 Action 仍可执行，按影响评估处理失效内容。Task 保留身份与当前执行状态，每版通过独立记录保存任务安排和依赖快照。
- 已完成任务不因重规划重置，成果仍适用时直接使用；未开始且内容未变的工作沿用 Task，可按校验结果调整时间。实质不同的工作新建 Task 并记录替代关系，不再需要的任务按状态规则取消、保留历史。
- 进行中的任务不得被重规划自动取消或大幅改变；影响当前工作时请求用户决定。候选未采用时不提前改变已有任务，新版采用时按既定事务边界保存任务变更、版本安排和当前版本指针。
- Revalidate 必须重新运行 Hard Constraint、Dependency、Conflict 和 Soft Constraint。
- Reapprove 仅在新计划产生或改变外部写 Action 时发生。
- 旧批准不能跨参数版本复用。

## Anti-loop controls

1. 只有有效状态变化才触发。
2. 使用 fingerprint 去重。
3. 使用 cooldown 防止抖动。
4. 每个 Monitor 必须可暂停、取消或过期。
5. 重规划设置最大次数。
6. Attention Model 决定是否主动打断用户。

## V0.1 subset

V0.1 只实现时间型 Trigger、Routine recurrence、内部状态变化和测试替身驱动的 Calendar 变化。不实现真实价格、天气、邮件和航班监控。
