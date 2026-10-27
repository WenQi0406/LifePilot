# LifePilot Development Plan

## Current status

| 项目 | 状态 |
| --- | --- |
| Product Design V1.1 | 已冻结，可进入技术设计 |
| Domain Model | LifeObject、Event、DateWindow、ObjectSource 及 draft→active 转换部分实现；其他实体、状态转换和数据库映射未完成 |
| Decision Flows | 已定义，待转为服务与状态机 |
| Technical Design | 部分已确认，按开发切片继续细化；时间表达存在待评审缺口 |
| Repository Scaffold | 已有四层目录、health 接口、测试与静态检查；数据库及迁移尚未接入 |
| V0.1 Implementation | 进行中：领域基础对象、draft→active、Event 最小 API 请求与数据视图及草稿候选组装、Repository、Unit of Work、Clock 与 ID Generator Port、LifeObject 内存版本推进、application 存储错误契约；尚未实现对象识别与 Router/Handler、数据库仓库、真实事务和业务 API 完整链路 |

状态更新：2026-10-27。详细能力边界、延期项与验收条件见 [实现状态与待办](docs/implementation-status.md)。

## 增量开发约定

- 采用导师式结对，每次推进一个约 15～30 分钟的小步骤：说明问题和验收例子 → 实现 → Review → 测试与静态检查 → 更新文档 → 用户确认 → Git 提交与推送 → 核实同步结果 → 下一小节。
- 每次开始新小节前检查上一小节是否已提交并成功推送。用户在验收后回复“继续”时，先完成上一小节的提交和推送，再推进新内容，不重复请求已授权的常规推送。用户明确要求暂不提交或推送时按其指示处理。
- 只暂存已验收且属于本小节的明确文件或变更；不使用无差别暂存混入临时文件、秘密或未完成草稿。保留其他工作区内容，不为清空工作区删除文件。
- 推送失败时报告原因并处理，不声称远程已同步、不进入新小节；不自动强推。提交记录说明具体变更，交付时报告提交编号、验证结果和推送状态。
- 后续新增函数前添加简短中文备注，说明函数职责或关键约束；备注不重复函数名和代码字面含义。
- 以下阶段用于表达整体目标，不要求所有技术细节全部完成后才开始编码；当前切片所依赖的规则必须先明确。
- 明确区分已验收、部分实现、未实现和延期；测试通过只证明覆盖的行为，不代表整体 MVP 完成。
- 未完成项必须记录稳定编号、影响、恢复时机和验收条件；延期不是删除需求。
- V0.1 范围内的需求可以推迟到后续步骤，但移至后续版本必须另行确认并同步范围文档。当前不将时间表达缺口默认改为 V0.2。
- 每个切片开始前核对正常例子、反例、缺失信息与暂不支持的输入；出现语义冲突先报告，不靠错误默认值继续实现。
- 每个切片同步维护 `docs/development-handoff.md`：开始时记录当前小节和边界，验收后记录验证结果，后续恢复时结合 Git 状态核对。交接快照只记录近期开发现场，不得覆盖产品或技术设计。

## Phase 1 — Technical Design

产出：

- `docs/technical-design.md`
- `docs/database-schema.md`
- `docs/api-contract.md`
- `docs/llm-contracts.md`
- `docs/testing-strategy.md`

必须解决：

1. 模块边界与依赖方向。
2. LifeObject 继承模型如何落库。
3. Transaction、Change Set 和 Plan Version 的边界。
4. Handler Registry 和 Intervention Router 接口。
5. LLM Structured Output schema 与验证失败处理。
6. Action 状态机和 Approval Token 失效机制。
7. Monitor/Scheduler 在 V0.1 中的最小实现。

## Phase 2 — Project Scaffold

建议技术栈：

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- PostgreSQL
- Alembic
- Pytest
- Docker Compose

完成标准：

- 服务可启动。
- `/health` 返回成功。
- PostgreSQL 可连接。
- Alembic 可升级和回退一版。
- 测试、格式化和类型检查可运行。
- 配置通过环境变量加载，仓库不包含秘密信息。

## Phase 3 — Domain Core

- LifeObject、Event、Commitment、Goal、Routine。
- Task、Dependency、Constraint、Plan、PlanVersion。
- 状态转换与领域错误。
- Repository 接口和数据库实现。

## Phase 4 — Intake and Intervention

- Natural-language extraction contract。
- 日期精度模型。
- Entity Resolution。
- Complexity Assessment。
- Intervention Policy Router。
- 五个独立 Handler。

## Phase 5 — Validation and Permission

- Hard/Soft Constraint。
- Dependency DAG validation。
- Calendar/Deadline/Resource conflict。
- Material trade-off escalation。
- Permission Policy。
- Action 状态机与 Audit Log。

## Phase 6 — Minimal Monitoring

- 时间型 Trigger。
- Routine recurrence。
- 内部状态变化。
- 去重、冷却和过期。
- Replan → Revalidate → Reapprove 闭环的最小实现。

## Deferred

- Gmail 发送。
- 购买、支付、预订。
- 天气、价格和航班实时监控。
- 复杂多 Agent。
- 完整 MCP。
- 移动端。
