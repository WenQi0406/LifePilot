# Flow 02 — Intervention Decision

## Purpose

判断系统是否介入以及介入到什么程度。输出决定后续 Handler，不是普通分类标签。

## Assessment dimensions

| 维度 | 问题 |
| --- | --- |
| Complexity | 需要多少步骤、依赖、参与者和资源？ |
| Urgency | 距离事件或截止日期还有多久？ |
| Impact | 遗忘、失败或延迟会造成什么后果？ |
| Uncertainty | 信息是否缺失，外部条件是否容易变化？ |

四维是综合评估，不是数学乘法。V0.1 不使用未经验证的固定分数阈值；采用确定性规则优先、LLM 输出结构化理由、服务端校验结果的混合方式。

## Decision tree

```mermaid
flowchart TD
    A[LifeObject + Context] --> B{需要系统介入?}
    B -- 否 --> N[NONE]
    B -- 是 --> C{只需在时间点提醒?}
    C -- 是 --> R[REMINDER]
    C -- 否 --> D{能否用一个明确任务完成?}
    D -- 是 --> S[SIMPLE_TASK]
    D -- 否 --> E{是否围绕一个事件或责任准备?}
    E -- 是 --> P[PREPARATION_PLAN]
    E -- 否 --> F{是否需要长期多阶段管理?}
    F -- 是 --> W[FULL_WORKFLOW]
    F -- 否 --> G[请求澄清或选择较低介入级别]
```

## Level definitions

| Level | 适用条件 | 禁止行为 |
| --- | --- | --- |
| NONE | 无管理价值或仅需短期上下文 | 不生成 Task/Plan |
| REMINDER | 核心诉求是到时提醒 | 不生成无关准备任务 |
| SIMPLE_TASK | 单步、明确、可完成 | 默认不拆成多任务计划 |
| PREPARATION_PLAN | 围绕一个 Event/Commitment 的多项准备 | 不自动升级成长周期 Goal 系统 |
| FULL_WORKFLOW | 长期、多阶段、需里程碑和持续适应 | 不在缺少成功标准时盲目展开 |

## Context sensitivity

同一个对象可因上下文得到不同结果。例如护照一年后到期可能是 REMINDER；三个月后有国际旅行时可能升级为 PREPARATION_PLAN；作为整体移民计划的一部分时可以成为 FULL_WORKFLOW 下的 Milestone/Task。

## Decision output

```json
{
  "level": "PREPARATION_PLAN",
  "reason": "事件前需要多个有依赖关系的准备任务",
  "confidence": 0.91,
  "dimensions": {
    "complexity": "medium",
    "urgency": "medium",
    "impact": "high",
    "uncertainty": "low"
  }
}
```

## Alpha 0 implementation boundary

当前 Alpha 0 只对已由对象识别确认 `NEW` 的 draft Event 使用确定性固定路由，输出 `NONE`、解释原因和置信度 1.0。`DUPLICATE`、`NEEDS_CLARIFICATION` 或已 active 的对象不得进入该路由。该最小结果不替代完整 `InterventionDecision`、四维评估、LLM 结构化判断或后续其他四级路由。
