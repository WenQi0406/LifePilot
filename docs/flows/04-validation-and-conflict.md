# Flow 04 — Validation, Conflict and Attention

## Purpose

AI 生成的 Change Set 不能直接执行。确定性服务必须验证约束、依赖和冲突，再决定是否需要用户取舍。

## Flow

```mermaid
flowchart TD
    A[Candidate Change Set] --> B{Hard Constraint 满足?}
    B -- 否 --> C{可以安全重规划?}
    C -- 是 --> R[返回对应 Handler]
    C -- 否 --> U[请求用户修改目标或约束]
    B -- 是 --> D{Dependency 完整 可达 无环?}
    D -- 否 --> E{可以确定性修复?}
    E -- 是 --> D
    E -- 否 --> U
    D -- 是 --> F{存在冲突?}
    F -- 否 --> G[应用 Soft Constraint 优化]
    F -- 是 --> H[评估影响与解决空间]
    H --> I{涉及实质性取舍?}
    I -- 否 --> J[自动优化候选计划]
    J --> B
    I -- 是 --> K[向用户提供选项并等待决定]
    K --> B
    G --> L[确定 Validated Change Set]
    L --> M[分配 Attention Level]
    M --> N[决定呈现方式]
```

## Dependency validation

必须检查：

1. 前置任务存在。
2. 前置任务状态可达。
3. 执行顺序有效。
4. 依赖图无循环。

无法确定性修复时，把任务标记 `blocked` 并请求澄清。

## Conflict types

| 类型 | 定义 |
| --- | --- |
| Calendar | Event 时间重叠 |
| Task Deadline | 可用时间小于任务预计总时长 |
| Resource | 用户、地点、车辆、预算或设备不可同时使用 |
| Goal | 两个目标争夺关键时间、预算或优先级 |

## Material trade-off

若调整影响 Hard Constraint、重要目标、外部承诺、显著费用、他人或不可逆结果，则属于实质性取舍，必须由用户决定。

“自动优化”只允许修改尚未执行的候选计划，不代表可以自动修改外部日历或预约。

## Validation order

```text
Hard Constraint
→ Dependency
→ Conflict
→ Material trade-off
→ Soft Constraint
→ Attention
```

重规划后必须从 Hard Constraint 重新运行，不得只复查发生过冲突的节点。应设置重规划次数上限，超过后交给用户。

## Candidate persistence and application

等待用户取舍时允许持久化候选快照、选项和决策记录，以便结束事务后恢复处理；不得将其作为已经生效的业务变更或可执行 Action。用户决定后必须基于最新数据从 Hard Constraint 开始重新校验，通过后才能应用变更并进入相应权限流程。

LifeObject 本身与关联计划是否可独立接纳，按各自适用规则判断。可以独立成立的内容可以设计为独立变更单元并分别校验；必须共同成立的修改应作为同一不可分割 Change Set 一起校验、一起提交，不能为绕过冲突而选择性保存一部分。

修改已有 LifeObject 时，应用层把读取到的版本交给 Repository。Repository 必须在同一个数据库原子更新中检查该版本并保存；成功后将数据库版本和当前内存对象各推进一次。版本已变化时拒绝旧修改，重新读取最新对象并从适用校验开始处理，不能直接用旧候选覆盖新数据。数据库原子更新、冲突转换和重新校验链路仍待实现。

## Attention model

| Level | 呈现方式 |
| --- | --- |
| CRITICAL | 立即明显提醒，必要时要求确认已读 |
| IMPORTANT | 主动提醒并进入 Action Needed |
| NORMAL | Daily Brief 或普通任务列表 |
| BACKGROUND | 后台保存或 Weekly Planning |

Attention 决定呈现方式，不改变计划的有效性，也不等同于 LifeObject priority。

## Alpha 0 implementation boundary

当前 Alpha 0 只对 NONE Handler 的保存建议执行最小 Event 接纳校验；忽略结果在此前结束，不伪装成校验拒绝。校验时重新读取候选当前状态，只允许仍为 draft、日期精度为 `unknown`、来源为用户输入的 Event 通过。其他日期精度和系统生成来源明确拒绝，候选保持原状态。

标题、时间组合、UTC 等对象自身规则继续由 domain 构造和状态方法保证，application 不重复实现。接纳结果区分 `PASSED` 与 `REJECTED` 并提供原因，但只是当前调用时的判断，不是可长期复用的有效证书；本步骤不执行激活、持久化、跨对象冲突检查或完整 Change Set 校验。

接纳结果为 `PASSED` 后，Alpha 0 application 通过 Clock 获取可信时间并调用 domain `activate()` 执行 `draft → active`。`REJECTED` 结果不得读取 Clock 或修改候选；Clock 故障、无时区时间和重复激活继续失败且不留下部分状态修改。激活只改变内存对象状态与 `updated_at`，不推进持久化版本，也不表示数据库已经保存。
