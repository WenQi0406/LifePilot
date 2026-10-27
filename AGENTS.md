# LifePilot Project Guidance

## Required reading

开始或恢复开发会话时，必须先读取：

1. `README.md`
2. `PLANS.md`
3. `docs/development-handoff.md`
4. `docs/implementation-status.md`

在修改任何领域、规划、权限或监控代码前，还必须读取：

1. `docs/product-design-v1.1.md`
2. `docs/domain-model.md`
3. `docs/mvp-scope.md`
4. `docs/technical-design.md`
5. 与当前任务对应的 `docs/flows/*.md`

开始编码前，先用简短文字确认将实现的流程和明确不实现的内容。

## Session recovery

新会话、长会话压缩或聊天历史缺失后，不得只依赖聊天记忆继续编码。先按 `docs/development-handoff.md` 的恢复步骤读取文档并执行 Git 检查，再向用户报告最后提交、已完成能力、未提交内容、验证状态和下一步。

Git 状态与交接快照不一致时，以 Git 中可验证的提交和差异为准，并在继续前报告冲突。每个小步骤都要同步维护交接快照；该快照只记录开发现场，不得覆盖产品设计和技术设计。

## Architectural rules

1. LLM 只负责意图理解、结构化抽取、复杂语义判断、计划生成和自然语言响应。
2. 日期计算、状态转换、依赖图、冲突检测、权限、幂等、持久化和执行必须由确定性代码负责。
3. LLM 不得直接访问数据库或外部服务；必须通过 application service / port / tool 接口。
4. `InterventionLevel` 是路由决策，不是普通标签；不同级别必须调用不同 Handler。
5. `NONE` 不生成任务；`REMINDER` 不得无故升级为 Plan；`SIMPLE_TASK` 默认只生成一个 Task。
6. `PREPARATION_PLAN` 围绕一个 Event 或 Commitment；`FULL_WORKFLOW` 面向长期、多阶段 Goal。
7. 必须先满足 Hard Constraint，再处理冲突，最后优化 Soft Constraint。
8. Task Dependency 必须完整、状态可达且无环。
9. 涉及实质性取舍时必须由用户决定，不得由模型代替用户选择。
10. Level 0 Read、Level 1 Suggest 不得错误进入外部写 Action 状态机。
11. Level 2/3 外部写操作必须形成 Action，并按权限策略审批。
12. Action 参数发生实质变化时，旧批准失效，新 Action 必须重新批准。
13. Replan 必须生成可追踪版本，不得静默覆盖原 Plan。
14. Monitor 只在有效状态变化时触发；必须支持去重、冷却、过期和停止。
15. 任何重新规划都不能绕过 Constraint、Conflict 和 Permission 校验。

## MVP boundaries

- 严格遵守 `docs/mvp-scope.md`。
- 不实现真实购买、支付、预订或自动发送邮件。
- 不实现复杂多 Agent。
- V0.1 通过 Provider Port 和测试替身验证 Calendar 行为；真实 Google OAuth 集成放到后续版本。
- 不因底层模型通用而在第一版暴露全部能力。

## Engineering expectations

- Python 代码使用类型标注。
- API 输入输出使用显式 schema。
- 领域状态转换必须有单元测试。
- 时间统一以带时区的 UTC 存储，在边界层转换用户时区。
- 数据库迁移必须可重放。
- 外部写入必须使用幂等键或等价防重机制。
- 日志不得保存敏感正文、Token 或完整凭据。
- 测试覆盖正常路径、拒绝路径、失败路径和重复调用路径。

## Documentation rule

若功能行为、状态、权限或流程发生变化，必须同步更新：

1. 对应 `docs/flows/*.md`；
2. `docs/domain-model.md` 中的字段或状态；
3. `docs/mvp-scope.md` 中的范围或验收标准；
4. 相应自动化测试。
