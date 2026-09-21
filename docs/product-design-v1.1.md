# LifePilot Product Design Specification V1.1

## 1. Product statement

LifePilot 是一个 AI Personal Operations System，将用户的 Event、Commitment、Goal 和 Routine 转换为协调一致的 Plan、Task、Reminder 和受权限控制的 Action。

英文定位：

> An AI personal operations system that turns commitments, events, goals, and routines into coordinated plans and actions.

## 2. Problem

传统 Todo 或 Reminder 产品要求用户自己识别任务、拆解步骤、安排时间、处理冲突并在变化后重做计划。LifePilot 接受“生活中将发生什么”的描述，负责把信息转成结构化对象并在恰当程度上介入。

## 3. Objectives

1. 自然语言转为结构化 LifeObject。
2. 判断是否真的需要规划，避免过度代理。
3. 根据介入级别走不同处理链。
4. 生成相关、可执行、有依赖关系的任务。
5. 用确定性服务检查日期、约束、依赖和冲突。
6. 对外部操作实施清晰的权限和审批。
7. 在条件变化时进行影响评估和安全重规划。

## 4. Non-goals for V0.1

- 不是通用聊天机器人。
- 不是自动替用户做所有决定的自治 Agent。
- 不是旅行、生日或搬家等固定场景集合。
- 不提供自动购买、支付、预订或邮件发送。
- 不构建复杂多 Agent 平台。

## 5. Design principles

### 5.1 General model, narrow MVP

底层模型支持 Event、Commitment、Goal、Routine 和未来扩展，但 V0.1 只实现自然语言抽取、介入判断、基础计划、任务、依赖、约束、内部日历感知和审批模拟。

### 5.2 Probabilistic AI, deterministic core

LLM 负责：

- Intent detection
- LifeObject extraction
- Semantic matching suggestions
- Complexity assessment rationale
- Plan generation
- Natural-language response

确定性代码负责：

- Date normalization
- State transition
- Dependency validation
- Constraint validation
- Conflict detection
- Permission enforcement
- Persistence
- Trigger execution
- Idempotency

### 5.3 Minimum necessary intervention

系统使用 `NONE`、`REMINDER`、`SIMPLE_TASK`、`PREPARATION_PLAN`、`FULL_WORKFLOW` 五级介入策略。该字段决定 Handler，不是 UI 标签。

### 5.4 Human control

AI 可以分析、推荐和起草。影响外部系统、他人、金钱或不可逆数据的操作必须遵循 Permission Policy。

## 6. Users and jobs-to-be-done

用户希望：

- 告诉系统未来事件，而不用自己拆解所有准备项。
- 不忘记重要到期日和责任。
- 把长期目标转换为阶段计划。
- 发现日历、截止日期和资源冲突。
- 在计划变化时知道哪些内容受到影响。
- 清楚地区分建议、批准和已经执行的操作。

## 7. Core capabilities

| 能力 | 说明 |
| --- | --- |
| Remember | 保存重要对象并在合适时间提醒 |
| Prepare | 为一个 Event/Commitment 生成准备链 |
| Plan | 将 Goal 拆成 Plan、Milestone、Routine 和 Task |
| Coordinate | 处理对象、时间、依赖和资源冲突 |
| Decide | 提供决策支持，不代替用户进行实质性取舍 |
| Execute | 经权限检查后执行内部或外部 Action |
| Monitor | 观察时间、状态或外部条件 |
| Adapt | 变化后评估影响、重规划并重新审批 |

## 8. Life horizon

- Today：当前事件、紧急任务和关键提醒。
- This Week：准备事项和近期截止日期。
- Next 30 Days：旅行、更新和中期准备。
- Next 90 Days：重大责任、目标和资源安排。
- Long Term：职业、学习、储蓄和个人项目。

## 9. Functional requirements

- FR-01：系统应从自然语言提取一个或多个 LifeObject 候选。
- FR-02：系统应保留模糊日期精度，不得擅自虚构准确日期。
- FR-03：系统应区分新建、更新、取消和潜在重复对象。
- FR-04：系统应输出 Intervention Level、理由和置信度。
- FR-05：不同 Intervention Level 必须调用不同 Handler。
- FR-06：系统应支持 Plan、Milestone、Task、Reminder、Dependency、Constraint。
- FR-07：系统应验证 Hard Constraint，并在多个可行方案中优化 Soft Constraint。
- FR-08：系统应拒绝缺失、不可达或循环的 Task Dependency。
- FR-09：系统应检测 Calendar、Task Deadline、Resource 和 Goal Conflict。
- FR-10：涉及实质性取舍时，系统应向用户提供选项并等待决定。
- FR-11：系统应为提醒事件分配 Attention Level。
- FR-12：系统应按权限等级处理读取、建议、草稿和明确审批。
- FR-13：系统应严格区分 Suggestion、Approved Action 和 Executed Action。
- FR-14：Action 参数变化后，应使旧批准失效。
- FR-15：Update/Cancellation 应传播到受影响的计划、任务、提醒和 Action。
- FR-16：需要持续跟踪的对象应注册 Monitor/Trigger。
- FR-17：变化后应执行 Impact Assessment → Replan → Revalidate；仅当外部写 Action 新增或参数变化时执行 Reapprove。

## 10. Resolved design corrections from V1.0

1. Complexity Assessment 使用四维综合判断，不表示数学乘法。
2. Intervention Level 改为连续决策树和策略路由。
3. 五级介入策略拥有独立处理链，只在输出 Change Set 后汇合。
4. Dependency 校验增加失败、修复和人工澄清分支。
5. Level 0 和 Level 1 不进入外部写 Action 状态机。
6. Monitor 增加“无变化继续等待”的明确分支。
7. Adaptation 在 Reapprove 后继续 Execute、Feedback 和 Continue/Stop 判断。

## 11. Evaluation

- LifeObject classification accuracy
- Date extraction and precision accuracy
- Entity update/cancellation accuracy
- Intervention routing accuracy
- Task relevance
- Over-planning rate
- Constraint compliance
- Dependency validity
- Conflict detection accuracy
- Permission safety
- Duplicate action rate
- Replanning stability
