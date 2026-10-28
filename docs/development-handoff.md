# LifePilot Development Handoff

## 用途与权威边界

本文件是会话恢复用的短快照，记录最近开发现场、验证结果和下一步。它不定义产品行为，也不能覆盖 `docs/product-design-v1.1.md`、`docs/domain-model.md`、`docs/mvp-scope.md`、`docs/flows/*.md` 或 `docs/technical-design.md`。

Git 是代码状态的最终依据。每次恢复任务都必须重新执行 `git status --short --branch` 和 `git log -3 --oneline`，不能只相信本文件中的提交号。

## 当前开发现场

- 记录日期：2026-10-28
- 正式工作目录：`D:\Projects\LifePilot`
- 正式分支：`main`
- 最近已确认并推送的仓库提交：`5211131 Add Alpha 0 NONE routing`
- 最近已确认并推送的业务切片：`5211131 Add Alpha 0 NONE routing`
- 最近全量验证：235 个测试通过；Ruff、Ruff 格式和 mypy 通过
- 开发模式：敏捷纵向切片；当前发布目标为 Alpha 0 — Event Inbox
- 已知第三方警告：当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 弃用警告
- 保留文件：根目录 `test.py` 是未跟踪的个人临时文件，不修改、不检查、不提交

此前失败的 Codex 会话分叉留下 `C:\Users\Wen Qi\.codex\worktrees\4fd6\LifePilot`。它处于 detached HEAD，指向 `7f38875`，没有正式代码改动。未经用户明确要求，不清理该工作树。

## 最近完成的实现

1. `EventCreateRequest` 当前只接受严格字符串 `title`，并拒绝额外字段。
2. application 的 `build_draft_event` 使用可信 `user_id`、`Clock` 和 `IdGenerator` 构造内存中的 Event。
3. 可选的可信 `input_record_id` 会写入 `ObjectSource`；没有输入记录时保持 None。
4. 候选 Event 使用 `DatePrecision.UNKNOWN`，保持 `DRAFT`、版本 1，不激活、不持久化、不调用外部服务。
5. domain 继续负责标题去空白、空标题拒绝和带时区 UTC 时间检查。
6. 正式创建链路仍不得绕过对象识别、Intervention Router、对应 Handler 和确定性校验。
7. `InterventionLevel` 已定义五个固定的小写字符串值，为 Router 和 Handler Registry 提供稳定类型。
8. application 已定义 Alpha 0 对象识别的三种结果及最小不变量，但尚未实现匹配算法或 Repository 查询。
9. application 已通过 `EventMatchFinder` Port 和确定性 Resolver 实现保守匹配顺序；真实查询实现尚未接入。
10. Alpha 0 已实现只接受 `NEW` draft Event 的固定 NONE 路由结果；完整 Router 和 Decision 尚未实现。
11. Alpha 0 已实现 NONE Handler 保存建议及忽略结果契约；当前固定处理只建议保存，不直接写库。

详细能力与未实现范围见 `docs/implementation-status.md`。

## 当前小节

Alpha 0 NONE Handler 的保存建议与忽略结果已实现、通过检查并获用户验收；提交与推送状态以 Git 为准。

本小节不实现自动忽略策略、Registry、通用 Change Set、确定性校验、Event 激活、Repository 写入、Task、Plan、Reminder 或外部 Action。

当前小节完成后应满足：

1. Handler 结果明确区分保存建议与忽略并结束，不使用模糊布尔值。
2. 保存建议必须携带 draft Event 候选；忽略结果不得携带待保存候选。
3. 只有 `NONE` 路由可以调用该 Handler，其他介入级别必须拒绝。
4. Alpha 0 当前只产生保存建议；尚无产品依据时不擅自忽略明确提交的 Event。
5. Handler 不直接激活或保存 Event，也不生成 Task、Plan、Reminder 或外部 Action。
6. 聚焦 10 个测试和全量 235 个测试、Ruff、格式、mypy 与差异空白检查通过。

## 下一实现步骤

本小节验收并推送后，下一小步定义最小 Handler Registry，将固定 `NONE` 路由映射到 NONE Handler；仍不接业务端点或持久化写入。

## 会话恢复步骤

1. 确认当前目录是 `D:\Projects\LifePilot`。
2. 读取 `AGENTS.md`、`README.md`、`PLANS.md` 和本文件。
3. 读取 `docs/implementation-status.md`、`docs/technical-design.md` 及当前任务对应的产品和流程文档。
4. 执行 `git status --short --branch` 和 `git log -3 --oneline`。
5. 检查本文件记录与 Git 是否一致；Git 有未提交修改时先阅读差异，不能覆盖或删除。
6. 用简短文字向用户报告：最后提交、已完成能力、未提交内容、验证状态和下一步。
7. 出现文档、代码或 Git 状态冲突时停止编码并报告。

## 维护规则

- 每个小步骤开始时更新“当前小节”和“下一实现步骤”。
- 测试完成后更新最近验证结果和明确限制。
- 用户确认并推送后，下一次修改本文件时更新最近已确认的业务切片。
- 只保留恢复工作所需的近期信息；更早历史交给 Git 和 `docs/implementation-status.md`。
- 不在本文件记录 Token、凭据、敏感正文或只存在于个人环境的秘密信息。
