# LifePilot Agile Development Plan

## 开发模式

自 2026-10-27 起，项目采用**敏捷纵向切片**：每个可用增量贯通必要的 API、application、domain、infrastructure 和测试，再进入下一个增量。原有 Phase 仍作为 V0.1 能力清单，不再要求按技术层全部完成后才开始端到端交付。

本次调整只改变实现顺序和进度记录方式，不修改产品基线。`docs/product-design-v1.1.md`、`docs/domain-model.md`、`docs/mvp-scope.md`、`docs/technical-design.md` 和 `docs/flows/*.md` 中已确认的规则继续生效。

采用该模式的依据：

1. 产品目标、领域边界和关键安全规则已经足以约束首条业务链路。
2. 四层目录、Event 基础模型、Repository／Unit of Work Port 和自动化检查已经具备，适合开始纵向集成。
3. 当前缺少用户可以运行的完整业务链路，继续横向扩展所有领域实体会推迟真实反馈。
4. 技术设计仍有时间语义等缺口，因此采用“当前切片需要什么，就先评审什么”的方式，避免一次性完成全部设计，也避免带着未决规则编码。

敏捷开发不表示跳过既定流程。正式业务入口仍必须经过适用的对象识别、Intervention Router、对应 Handler、确定性校验、Repository 和 Unit of Work；涉及外部写入时仍必须经过 Permission 与 Action 流程。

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

## 进度看板

| 观察维度 | 当前进度 | 说明 |
| --- | --- | --- |
| 工程与领域基础 | 约 20%～25% | 粗略规划估算；已建立测试、静态检查、四层目录及部分 Event/Port 基础，不作为验收证据 |
| 用户可见能力 | 约 5%～10% | 只有 health API 和可独立测试的内部组件，尚无可持久化的业务 API |
| V0.1 验收标准 | 0 / 27 条端到端完成 | 部分底层规则已有单元测试，但尚无一条达到完整产品链路的验收条件 |
| 当前内部 Alpha | 0 / 10 条完成 | 目标见下节；现有基础代码会被复用，但只有贯通后才勾选 |
| 自动化基线 | 196 个测试通过 | 最近已确认提交的结果；当前工作区变更完成后必须重新运行 |

百分比只用于观察投入方向，不用于宣称交付完成。发布进度以可运行增量的验收清单为准。

## 当前发布目标：Alpha 0 — Event Inbox

目标用户是项目开发者和项目所有者。用户通过本地 FastAPI／Swagger 提交一个当前支持范围内的 Event，系统经过正式处理链保存到 PostgreSQL，并能在服务重启后查询到它。该版本用于尽早验证架构、事务和产品流程，不代表 V0.1 已完成。

Alpha 0 只支持创建和查看最小 Event；日期精度保持 `unknown`。不生成 Reminder、Task 或 Plan，不接入 Calendar，不调用真实 LLM，不执行外部 Action，也不支持更新和取消。

完成标准：

- [ ] 接受一个边界明确的最小 Event 输入，API 使用显式请求 schema，并从可信运行上下文取得用户身份。
- [ ] 输入经过当前适用的对象识别，不能靠临时端点绕过正式流程；首版至少能安全区分新建、明确重复与需要澄清，不能仅凭同标题自动合并。
- [ ] Intervention Router 产生 `NONE` 决策，Registry 调用 NONE Handler；Handler 不生成 Task 或 Plan。
- [ ] 候选经过当前适用的确定性校验后，才允许从 draft 转为 active。
- [ ] application 通过 Repository 和 Unit of Work 在一个事务中保存，不直接依赖 SQLAlchemy。
- [ ] PostgreSQL 使用 Alembic 建表，迁移可从空库升级并至少回退一版。
- [ ] 创建请求使用幂等键；重复请求返回同一业务结果，不产生第二个 Event。
- [ ] 提供按可信用户查询 Event 列表的 API，不能读取其他用户的数据。
- [ ] 业务拒绝返回可理解原因；数据库等系统故障记录安全日志，对用户返回通用繁忙信息。
- [ ] 自动化测试覆盖正常、拒绝、失败和重复调用路径；Ruff、格式、mypy 通过，README 包含本地启动和验证步骤。

## 交付路线

| 增量 | 用户可获得的能力 | 开始前必须解决的门槛 |
| --- | --- | --- |
| 当前基础切片 | 固定五种 `InterventionLevel`，为 Router/Registry 提供稳定类型 | 不加入评分、Handler 或路由算法 |
| Alpha 0 — Event Inbox | 创建、持久化并查询最小 Event | 最小对象识别、NONE 路由/Handler、事务、幂等和数据库映射 |
| Alpha 1 — Time-aware Event | 保存明确时间或安全保留模糊时间 | 先评审 TIME-01、TIME-02、TIME-04、TIME-05 中本增量需要的规则 |
| Alpha 2 — Reminder | 明确提醒请求只生成 Reminder | REMINDER 路由、Handler、提醒状态和适用校验 |
| Alpha 3 — Simple Task | 单步责任生成一个 Task | Task 最小模型、SIMPLE_TASK Handler 和直接约束 |
| Alpha 4 — Preparation Plan | 围绕 Event／Commitment 生成并校验准备计划 | Plan、PlanVersion、Dependency、Constraint、Fake Calendar 和冲突校验 |
| Alpha 5 — Permission & Action | Calendar Proposed Action 可审批、可防重地模拟执行 | Permission Policy、Action 状态机、审计和 Fake Calendar 写入 |
| Alpha 6 — Structured AI Intake | 通过 Fake LLM 契约验证抽取、路由依据和失败处理 | 输入记录、结构化输出校验、澄清与 Entity Resolution 完整边界 |
| Beta 0 — Full V0.1 | Goal、Routine、FULL_WORKFLOW、监控和重规划形成闭环 | 完成 V0.1 剩余验收标准与四条端到端场景 |

路线中的增量名称表示交付顺序，不把 V0.1 范围静默移到后续版本。每个增量开始前允许根据已获得的反馈调整顺序；若要改变产品范围，仍须按文档规则单独评审。

## 每个增量的完成定义

一个增量只有同时满足以下条件才能标为完成：

1. 对应验收例子可以通过公开入口运行，而不只是单元测试内部对象。
2. 没有绕过该场景适用的 Router、Handler、确定性校验、事务或权限边界。
3. 正常、拒绝、失败和适用的重复调用路径有自动化证据。
4. 全量测试、Ruff、Ruff format 和 mypy 通过；已知警告或限制有明确记录。
5. 相关实现状态、交接快照和启动说明已更新。
6. 用户完成验收，Git 提交已推送并核实本地与远端一致。

## 小步骤协作约定

- 采用导师式结对，每次推进一个约 15～30 分钟的小步骤：说明问题和验收例子 → 实现 → Review → 测试与静态检查 → 更新文档 → 用户确认 → Git 提交与推送 → 核实同步结果 → 下一小节。
- 每次开始新小节前检查上一小节是否已提交并成功推送。用户在验收后回复“继续”时，先完成上一小节的提交和推送，再推进新内容，不重复请求已授权的常规推送。用户明确要求暂不提交或推送时按其指示处理。
- 只暂存已验收且属于本小节的明确文件或变更；不使用无差别暂存混入临时文件、秘密或未完成草稿。保留其他工作区内容，不为清空工作区删除文件。
- 推送失败时报告原因并处理，不声称远程已同步、不进入新小节；不自动强推。提交记录说明具体变更，交付时报告提交编号、验证结果和推送状态。
- 后续新增代码在函数职责、关键决策分支、状态或 ID 含义及非显然约束处添加简短中文备注；备注不重复函数名和代码字面含义，也不为显而易见的赋值制造噪声。
- 以下阶段用于表达整体目标，不要求所有技术细节全部完成后才开始编码；当前切片所依赖的规则必须先明确。
- 明确区分已验收、部分实现、未实现和延期；测试通过只证明覆盖的行为，不代表整体 MVP 完成。
- 未完成项必须记录稳定编号、影响、恢复时机和验收条件；延期不是删除需求。
- V0.1 范围内的需求可以推迟到后续步骤，但移至后续版本必须另行确认并同步范围文档。当前不将时间表达缺口默认改为 V0.2。
- 每个切片开始前核对正常例子、反例、缺失信息与暂不支持的输入；出现语义冲突先报告，不靠错误默认值继续实现。
- 每个切片同步维护 `docs/development-handoff.md`：开始时记录当前小节和边界，验收后记录验证结果，后续恢复时结合 Git 状态核对。交接快照只记录近期开发现场，不得覆盖产品或技术设计。

## V0.1 能力清单（不再作为顺序门禁）

以下 Phase 保留用于检查 V0.1 是否遗漏能力。实际开发按上面的纵向增量推进。

### Phase 1 — Technical Design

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

### Phase 2 — Project Scaffold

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

### Phase 3 — Domain Core

- LifeObject、Event、Commitment、Goal、Routine。
- Task、Dependency、Constraint、Plan、PlanVersion。
- 状态转换与领域错误。
- Repository 接口和数据库实现。

### Phase 4 — Intake and Intervention

- Natural-language extraction contract。
- 日期精度模型。
- Entity Resolution。
- Complexity Assessment。
- Intervention Policy Router。
- 五个独立 Handler。

### Phase 5 — Validation and Permission

- Hard/Soft Constraint。
- Dependency DAG validation。
- Calendar/Deadline/Resource conflict。
- Material trade-off escalation。
- Permission Policy。
- Action 状态机与 Audit Log。

### Phase 6 — Minimal Monitoring

- 时间型 Trigger。
- Routine recurrence。
- 内部状态变化。
- 去重、冷却和过期。
- Replan → Revalidate → Reapprove 闭环的最小实现。

## V0.1 之外的延期项

- Gmail 发送。
- 购买、支付、预订。
- 天气、价格和航班实时监控。
- 复杂多 Agent。
- 完整 MCP。
- 移动端。
