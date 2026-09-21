# Flow 05 — Permission Gateway and Action State Machine

## Purpose

判断系统是否可以直接操作，以及如何区分建议、批准和已经执行的行为。

## Corrected flow

```mermaid
flowchart TD
    A[Validated Change Set] --> B{涉及外部操作?}
    B -- 否 --> C[保存内部对象]
    B -- 是 --> D[Permission Classification]
    D --> R[Level 0 Read]
    D --> S[Level 1 Suggest]
    D --> F[Level 2 Draft]
    D --> X[Level 3 Explicit Approval]
    R --> R1{已有读取授权?}
    R1 -- 是 --> R2[读取并返回结果]
    R1 -- 否 --> R3[请求连接或授权]
    S --> S1[输出 Suggestion]
    S1 --> S2{用户要求执行?}
    S2 -- 否 --> Z[结束]
    S2 -- 是 --> D
    F --> P[Proposed Action / Draft]
    X --> P
    P --> Q{需要逐次批准?}
    Q -- 是 --> W[Awaiting Approval]
    W --> Y{用户决定}
    Y -- 拒绝 --> J[Rejected / Cancelled / Keep Draft]
    Y -- 批准 --> G[Approved]
    Q -- 否 --> G
    G --> E[Executing]
    E --> H{结果确定?}
    H -- 成功 --> I[Completed]
    H -- 失败 --> K[Failed]
    H -- 不确定 --> L[Unknown: 查询外部状态]
```

## Permission classes

| 等级 | 行为 | 是否进入写 Action 状态机 |
| --- | --- | --- |
| Level 0 Read | 在已有授权范围内读取 | 否；可记录工具审计 |
| Level 1 Suggest | 输出建议，不写外部系统 | 否 |
| Level 2 Draft | 生成草稿或候选外部写入 | 有外部副作用时进入 |
| Level 3 Explicit Approval | 发送、购买、支付、预订、取消、删除 | 是，且必须明确批准 |

## Approval binding

批准必须绑定：

```text
action_id + action_version + parameter_hash + user_id
```

参数、收件人、金额、时间或目标资源发生实质变化时：

```text
原 Action → OBSOLETE
新 Action → PROPOSED
重新请求批准
```

## Execution safety

- 外部写入必须使用幂等键。
- 网络超时不等于执行失败；对发送、支付、预订先查询外部状态。
- 不得盲目重试可能重复产生副作用的操作。
- `APPROVED` 与 `COMPLETED` 必须是不同状态。

## Audit Log

至少记录：

```text
action_id, action_type, parameter_hash,
risk_level, status_before, status_after,
proposed_at, approved_at, executed_at,
approved_by, external_resource_id,
failure_reason
```

系统回复必须明确区分：AI Suggestion、Approved Action、Executed Action。

