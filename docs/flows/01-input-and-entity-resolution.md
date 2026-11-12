# Flow 01 — Input and Entity Resolution

## Purpose

把用户输入转成可信的 LifeObject 或 Change Set，同时正确处理模糊日期、新建、更新、取消和重复对象。

## Flow

```mermaid
flowchart TD
    A[用户自然语言输入] --> B[提取意图与候选字段]
    B --> C{当前决策所需信息足够?}
    C -- 否 --> D[请求最少必要澄清]
    D --> B
    C -- 是 --> E{日期是否模糊?}
    E -- 是 --> F{当前执行必须精确?}
    F -- 是 --> D
    F -- 否 --> G[保留 date_precision]
    E -- 否 --> H[标准化日期与时区]
    G --> I[Entity Resolution]
    H --> I
    I --> J{新建 更新 取消 重复?}
    J -- 新建 --> K[创建 Draft LifeObject]
    J -- 更新 --> L[匹配对象并计算影响]
    J -- 取消 --> M[标记 cancelled 并列出关联对象]
    J -- 重复 --> N[合并来源或请求确认]
    K --> O[标准化 Change Set]
    L --> O
    M --> P[级联处理需确认]
    N --> O
```

## Key decisions

### Information sufficiency

只询问当前步骤真正需要的信息。例如“下个月旅行”可以保存 month 精度；只有预订或精确排期时才询问具体日期。

### Date precision

支持：`exact`、`day`、`week`、`month`、`season`、`unknown`。不得把“下个月”擅自转换成某一天。

### Entity Resolution

匹配依据包括对象类型、标题语义、时间窗口、地点、参与者和来源。模型可以给候选，最终合并/更新由确定性服务完成。

Alpha 0 采用保守结果契约：没有匹配证据时返回新建；同一用户下可信输入记录已经关联 Event 时可以作为明确重复证据；只有标题相同而缺少身份依据时返回需要澄清，不得自动合并。该规则不把请求幂等键、对象 UUID 冲突或标题相等混同为实体重复，也不取消 V0.1 后续基于更多字段和语义候选的完整 Entity Resolution。

当前 application Resolver 已通过 `EventMatchFinder` Port 请求同用户证据：可信输入记录匹配优先；未命中时再查询同标题候选；多个同标题候选不任意选择；Port 故障向上传播而不伪装成新建。真实 Repository 查询、数据库唯一性和澄清响应尚未实现。

## Operation handling

| 操作 | 行为 |
| --- | --- |
| New | 创建 Draft LifeObject，保留来源和置信度 |
| Update | 更新现有对象，计算对 Plan/Task/Reminder/Action 的影响 |
| Cancel | 标记对象取消，列出关联对象，不自动执行不可逆级联 |
| Duplicate | 合并来源或在不确定时询问用户 |

## Creation and pending update boundary

新对象先构造为 draft。对象本身信息足够、规则成立，并完成当前适用校验且没有阻止其成立的未决取舍后，转为 active 并正式保存。active 表示已接纳并管理，不表示计划已全部确定或 Action 已批准执行。

领域对象当前只实现严格的 `draft → active` 转换。application 在确认接纳条件成立后调用该转换，再通过 Repository 和 Unit of Work 保存；领域方法本身不查询数据库、不替代校验，也不提前推进持久化版本。重复激活或无效更新时间不会留下部分状态修改。

Alpha 0 当前新增最小事务保存编排：只有内存处理结果为 `ACTIVATED` 时，application 才进入 Unit of Work，通过当前事务的 LifeObject Repository `add` Event，并在显式 `commit` 成功后返回同一对象。重复、待澄清、忽略和拒绝结果在进入事务前停止，不能误保存 draft 候选。

Repository `add` 成功不等于事务提交成功。新增或提交失败时异常向上传播，由 Unit of Work 回滚且不返回成功；本次已修改的内存 Event 不得继续作为正式结果使用。当前只有 application Port 和测试替身，尚未实现 SQLAlchemy、PostgreSQL、真实跨表原子写入或提交结果不确定恢复。

当前 application 的最小候选组装只使用可信 `user_id`、可选输入记录 ID、标题、系统时间和系统生成的 UUID 构造内存中的 draft Event；日期尚未进入该入口时保持 unknown。输入记录 ID 只用于来源追踪，不能由模型伪造，也不复制用户正文。该步骤不保存、不激活，也不是可以绕过本流程的正式创建入口。

“下个月旅行”等输入保留 month 精度，不因缺少具体日期一直停在 draft；后续需要精确排期时再澄清。若新对象本身仍需用户决定才能成立，只保存候选快照和决策记录，返回待决定，不声称已经正式创建。

修改已有对象而修改方案待确认时，原对象保持原值与状态。用户回复后重新读取、校验，再应用通过的变更。

明确的 Event 可以与尚待取舍的准备计划分别处理，但前提是它们可以独立成立并分别通过适用校验。不可分割的 Change Set 不得部分提交；此边界不绕过 Intervention Router、对应 Handler 或后续校验流程。

## Cancellation rule

取消 LifeObject 不等于自动取消所有外部安排。关联 Action 若涉及邮件、预订、删除或外部日历修改，必须重新进入权限网关。
