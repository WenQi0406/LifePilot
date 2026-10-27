# LifePilot V1.1 开工上下文包

**状态：Approved for Technical Design**  
**版本：1.1**  
**基线日期：2026-09-04**

**实现进度（2026-10-27）：** 已进入增量开发，当前完成部分领域基础对象、Event 最小 API schema、草稿候选组装及 application 基础 Port，尚未完成 V0.1。以上状态表示产品基线获准进入技术设计，不表示实现完成。最近开发现场见 [开发交接快照](docs/development-handoff.md)，完整能力和延期项见 [实现状态与待办](docs/implementation-status.md)。

**开发模式（2026-10-27 起）：** 采用敏捷纵向切片，先交付可运行的内部 Alpha，再逐步扩展到 V0.1 全部验收场景。产品规则、架构边界和安全校验不因迭代拆分而降低；当前发布目标与进度见 [开发计划](PLANS.md)。

## 1. 用途

本目录是 LifePilot 进入技术设计和编码阶段时的权威产品上下文。它把产品设计文档及后续讨论中确认的修正合并为可版本控制、可被新会话读取的 Markdown 文档。

新会话不得只依赖聊天记忆或流程图截图，应先读取本目录指定文件。

## 2. 产品定义

LifePilot 是一个 AI Personal Operations System：将用户用自然语言描述的 Event、Commitment、Goal 和 Routine，转换为相互协调的 Plan、Task、Reminder 和受权限控制的 Action，并在条件变化后安全地重新规划。

核心原则：

1. 理解生活对象，而不是预定义生活场景。
2. 数据模型保持通用，MVP 能力保持克制。
3. LLM 负责概率性理解与规划，传统程序负责确定性校验和执行。
4. Intervention Level 是执行路由，不是展示标签。
5. AI 不得把所有输入都升级为复杂工作流。
6. 外部写操作必须通过权限网关。
7. 旧批准不能自动沿用到参数已经变化的新 Action。

## 3. 文档导航

| 文件 | 作用 |
| --- | --- |
| `AGENTS.md` | 所有开发会话必须遵守的规则 |
| `PLANS.md` | 当前阶段、开发顺序和完成标准 |
| `docs/development-handoff.md` | 最近开发现场、验证结果、下一步和会话恢复步骤 |
| `docs/implementation-status.md` | 已实现能力、限制、延期项和验收记录 |
| `docs/product-design-v1.1.md` | 产品目标、能力、边界和需求基线 |
| `docs/domain-model.md` | LifeObject 及相关实体、状态和关系 |
| `docs/mvp-scope.md` | V0.1 范围、非目标和验收标准 |
| `docs/glossary.md` | 中英文术语和严格含义 |
| `docs/flows/01-input-and-entity-resolution.md` | 输入理解、新建、更新、取消 |
| `docs/flows/02-intervention-decision.md` | 介入级别完整决策树 |
| `docs/flows/03-handler-workflows.md` | 五种介入级别的独立处理链 |
| `docs/flows/04-validation-and-conflict.md` | 依赖、约束、冲突与注意力模型 |
| `docs/flows/05-permission-and-action.md` | 权限网关及 Action 状态机 |
| `docs/flows/06-monitor-and-adaptation.md` | 监控、触发、重规划闭环 |

## 4. 新会话启动方式

新会话第一条指令：

```text
请恢复 LifePilot V0.1 的当前开发现场。

先读取 AGENTS.md、README.md、PLANS.md、docs/development-handoff.md、
docs/implementation-status.md、docs/technical-design.md，以及当前任务对应的产品和流程文档。

再执行 git status --short --branch 和 git log -3 --oneline。
先不要写代码。请报告最后提交、已完成能力、未提交内容、验证状态、明确未实现内容和建议的下一个小步骤。
若文档与 Git 状态冲突，立即停止并报告，不得根据聊天记忆猜测。
```

## 5. 权威性规则

- 本目录文档优先于旧聊天回答、截图和 V1.0 草稿。
- 流程语义以文档正文和决策表为准，Mermaid 图用于表达关系。
- 修改核心行为时，代码、测试和对应流程文档必须在同一次变更中更新。
