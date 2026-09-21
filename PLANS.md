# LifePilot Development Plan

## Current status

| 项目 | 状态 |
| --- | --- |
| Product Design V1.1 | 已冻结，可进入技术设计 |
| Domain Model | 产品层已定义，待映射数据库 |
| Decision Flows | 已定义，待转为服务与状态机 |
| Technical Design | 下一步 |
| Repository Scaffold | 未开始 |
| V0.1 Implementation | 未开始 |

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

