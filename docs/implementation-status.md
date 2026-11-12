# 实现状态与待办

更新时间：2026-11-12。本文记录交付状态，不替代产品基线、领域模型或 MVP 验收标准。

## 状态含义

- 已验收：限定切片已实现、Review 和相关检查通过；不代表整个业务流程完成。
- 部分实现：有可运行代码，但仍缺少必要行为或完整链路。
- 未实现：只有设计或待办，没有可用实现。
- 延期：当前切片不推进；仍记录影响与恢复条件，不自动移出 V0.1。

未实现机制不得写成已有保障。每个后续步骤开始时更新相关条目，结束时记录测试证据；只有验收满足后才能关闭条目。

## 交付进度

- 开发模式：自 2026-10-27 起采用敏捷纵向切片，详见 `PLANS.md`。
- 当前阶段：从工程与领域基础建设转入首条端到端业务链路。
- 当前发布目标：Alpha 0 — Event Inbox，验收进度 0 / 10。
- V0.1 产品验收：`docs/mvp-scope.md` 的 27 条标准中，当前 0 条完成端到端验收；已有单元测试覆盖其中部分底层规则。
- 当前工作区自动化结果：281 个测试通过，Ruff、Ruff format、mypy 和差异空白检查通过；隔离验证环境保留 1 条 FastAPI／Starlette TestClient 第三方弃用警告。最近已提交业务切片的基线为 274 个测试。
- 粗略估算：工程与领域基础约 20%～25%，用户可见能力约 5%～10%。该估算只用于规划，不替代可运行增量和验收证据。

当前工作区已实现 Alpha 0 Event 的最小事务保存编排并通过全量检查和用户验收，等待提交与推送。下一小步将内存处理链与事务保存串成单一 application 创建用例。

## 当前可用能力

| 范围 | 状态与证据 | 限制 |
| --- | --- | --- |
| health API、四层目录、pytest／Ruff／mypy | 基础切片已验收；tests/test_health.py | 尚无业务 API 完整请求链路 |
| LifeObject 公共字段与接纳状态 | 已验收：UUID、标题、说明、重要程度、置信度、来源、初始 draft、UTC 时间、版本及严格的 draft→active 转换；test_life_object.py、test_life_object_metadata.py、test_life_object_source.py、test_life_object_status.py | 支持当前构造、读取、改名和首次激活；未实现其他状态转换、application 接纳编排、数据库重建和真实并发版本控制 |
| ObjectSource | 已验收：两种来源、可选输入 UUID、冻结字段、作为必填参数接入父类和 Event；test_object_source.py、test_life_object_source.py | application 的可信来源提供与输入记录持久化尚未实现 |
| Event 基础字段 | 已验收：固定类型、地点、时区名称、继承公共字段；test_event.py | 时区名称合法性校验尚未实现；类型标注不等于运行时输入校验 |
| Event 准确时间 | 已验收：拒绝无时区 datetime、统一 UTC、结束不得早于开始、相等允许、允许仅有一个端点；test_event.py | 不生成默认时长，不检测其他活动的冲突 |
| 日期窗口与基本组合 | 部分实现：DateWindow 结束晚于开始；exact 至少一个准确时刻且不带窗口；非 exact 不带准确时刻；unknown 不带窗口；test_date_window.py、test_event.py | 精度与窗口形状匹配未实现；不能声称已覆盖完整日期语义 |
| Event 最小 API schema | 已验收：EventCreateRequest 当前只接受严格字符串 title 并拒绝额外字段；EventView 显式输出 id、type、title、description、status；test_event_schema.py | 请求字段只是已确认的最小切片；未实现日期等完整请求字段、创建端点、持久化、正式接纳结果或完整 Event 响应契约 |
| Event 草稿候选组装 | 已验收：application 使用可信 user_id、可选 input_record_id、Clock 和 IdGenerator 构造 DatePrecision.UNKNOWN 的内存 Event；保留来源引用及 domain 标题和 UTC 时间检查；test_event_candidate.py | 只准备 draft，不激活、不持久化、不调用外部服务；未实现输入记录持久化、对象识别、Router、Handler、接纳校验或正式创建端点 |
| LifeObject Repository Port | 已验收：application 使用 Protocol 声明按用户读取、加入新对象和按预期版本保存；内存 Fake 验证正常保存与版本推进、全局重复 ID、目标不存在、旧版本及重复旧请求；test_life_object_repository.py | 只有接口和测试替身；未实现数据库原子更新、真实并发、存储异常转换、提交或回滚行为 |
| Unit of Work Port | 已验收：application 使用同步 Protocol 声明 Repository 入口、上下文管理、显式提交、回滚及用户排期锁；Fake 验证提交、未提交退出回滚、异常回滚并传播；test_unit_of_work.py | 只有接口和测试替身；未实现 Session、资源释放、数据库锁、提交故障转换或结果不确定恢复 |
| LifeObject 持久化版本推进 | 已验收：新对象从版本 1 开始；数据库原子更新成功后可将内存版本严格推进一次；非法版本不修改对象；test_life_object_version.py | 尚未实现数据库 Repository、原子版本条件、冲突错误转换、提交失败处理和重新读取校验 |
| application 存储错误契约 | 已验收：统一基类区分重复对象、写目标不存在、版本冲突、存储不可用和未知存储故障；对象与预期版本上下文可供 application 处理；test_storage_errors.py | 尚未实现 SQLAlchemy 错误识别与转换、异常链日志、HTTP 映射和提交结果不确定恢复 |
| Clock Port 与系统实现 | 已验收：application 通过 Protocol 获取当前时间，infrastructure 返回带时区 UTC，测试可使用结构兼容的固定时钟；test_clock.py | 尚未接入具体 application 用例；不负责自然语言日期、用户时区转换或 Scheduler |
| ID Generator Port 与 UUID v4 实现 | 已验收：application 通过 Protocol 获取内部对象 ID，infrastructure 生成不同的 UUID v4，测试可注入固定 UUID；test_id_generator.py | 尚未接入具体创建用例；对象 ID 不等同于幂等键，也不负责数据库唯一约束处理 |
| InterventionLevel 固定类型 | 已验收：五个 `StrEnum` 成员具有稳定的小写字符串值；test_intervention.py | 只定义路由结果类型；未实现 InterventionDecision、评分、Router、Registry、Handler 或 API schema，提交状态以 Git 为准 |
| Alpha 0 对象识别结果契约 | 已验收：`NEW`、`DUPLICATE`、`NEEDS_CLARIFICATION`、解释原因和可选匹配对象 ID；结果组合不变量由 test_entity_resolution.py 覆盖 | 未实现 Repository 查询、用户隔离、可信输入记录匹配、标题潜在匹配、语义匹配、合并、澄清响应或业务编排，提交状态以 Git 为准 |
| Alpha 0 保守 Event Resolver | 已验收：通过 `EventMatchFinder` Port 显式按用户查询；可信输入记录匹配优先，同标题仅澄清，多候选不乱选，故障不伪装为新建；test_event_entity_resolver.py | 只有 Port、决策函数和 Fake；未实现真实 Repository、数据库唯一性、澄清响应、合并、语义匹配或持久化查询，提交状态以 Git 为准 |
| Alpha 0 固定 NONE 路由 | 已验收：只接受 `NEW` draft Event，返回固定 NONE、解释原因和合法置信度；重复、待澄清和 active 对象被拒绝；test_intervention_router.py | 只服务 Alpha 0；未实现完整 InterventionDecision、四维评估、LLM 路由或其他四级路由，提交状态以 Git 为准 |
| Alpha 0 NONE Handler | 已验收：结果区分保存建议与忽略；保存建议携带 draft Event，忽略结果不携带候选；非 NONE 路由和 active Event 被拒绝；test_none_handler.py | Alpha 0 固定返回保存建议；未实现自动忽略策略、通用 Change Set、确定性校验、激活或持久化，提交状态以 Git 为准 |
| Alpha 0 Handler Registry | 已验收：泛型 Registry 按 InterventionLevel 解析固定 Handler；Alpha 0 工厂只注册 NONE；缺失级别明确失败且不降级；test_handler_registry.py | 尚未注册其余四级 Handler，不执行 Handler、不处理输出范围或持久化，提交状态以 Git 为准 |
| Alpha 0 Handler 输出范围 | 已验收：NONE 只接受精确 `NoneHandlerResult`；Task 等其他对象、扩展子类和其他路由级别均被拒绝；错误携带级别与实际类型；test_handler_output_scope.py | 只覆盖 Alpha 0 NONE；未实现其他级别输出契约、通用 Change Set、激活或持久化，提交状态以 Git 为准 |
| Alpha 0 Event 接纳校验 | 已验收：保存建议中的 Event 必须在校验时仍为 draft、日期精度为 unknown、来源为用户输入；其他情况返回拒绝且不修改候选；忽略结果不进入校验；test_event_admission.py | 只覆盖 Alpha 0 最小 Event；不重复 domain 自身规则，未实现其他日期精度、跨对象冲突、持久化或完整 ValidationResult，提交状态以 Git 为准 |
| Alpha 0 Event 激活编排 | 已验收：只有 PASSED 接纳结果可使用 Clock 调用 domain `activate()`；成功更新 active 与 UTC `updated_at`，保持 ID 和版本；拒绝、Clock 故障、无时区时间与重复激活不产生部分修改；test_event_activation.py | 已由内存用例调用；未接 Repository、Unit of Work、事务、版本推进或持久化，提交状态以 Git 为准 |
| Alpha 0 Event 内存处理链 | 已验收：对象识别分支短路；NEW 候选固定经过 Router、Registry、Handler、输出范围、接纳与激活；五种业务终态具有统一结果；test_alpha0_event_processing.py | 尚未与事务保存串成单一创建用例；无幂等、API、完整错误映射、真实 LLM 和其他干预级别，提交状态以 Git 为准 |
| Alpha 0 Event 事务保存编排 | 已验收：只允许 ACTIVATED 结果进入 UoW；Repository add 与显式 commit 位于同一工作单元；新增和提交故障回滚并传播；test_event_persistence.py | 只有 application Port 与测试替身；未实现 SQLAlchemy、PostgreSQL、跨表原子写入、提交结果不确定恢复、幂等或正式创建 API，提交状态以 Git 为准 |

公共时间处理已统一到 `lifepilot/domain/time_utils.py` 的 `normalize_utc_timestamp`；LifeObject 创建、改名及 Event 起止时间共同使用它。此次重构不改变产品规则。`test_time_utils.py` 覆盖无有效时区拒绝、UTC 与微秒保留、正负偏移跨年转换和重复标准化；不实现时区名称解析或自然语言日期处理。

截至公共时间函数重构的验收记录：全量 151 个测试通过；补全测试替身的类型接口后，相关 5 个测试重新通过，Ruff、格式和 mypy 全量通过。仍有两条第三方依赖弃用警告。该记录只针对当时快照；后续工作区修改必须重新检查。

截至 Event 最小 API 数据视图切片的验收记录：全量 156 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。数据视图不会修改领域对象，也不暴露 user_id、source 或内部字段。该结果不表示 Event 已正式保存或创建 API 已完成。

截至 LifeObject Repository Port 切片的验收记录：全量 157 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。Protocol 验证接口形状，不保证具体仓库的事务、权限、并发或错误处理行为。

截至 Unit of Work Port 切片的验收记录：全量 160 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。测试中的回滚行为属于 Fake 的契约示例，真实数据库实现仍须单独验证。

截至 LifeObject 持久化版本推进切片的验收记录：全量 167 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。测试只证明内存对象严格按 N 到 N+1 推进，数据库原子更新与并发冲突保护仍须由后续 Repository 集成测试验证。

截至 application 存储错误契约切片的验收记录：全量 172 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。当前验证稳定的异常分类、已知上下文和安全消息，不表示具体数据库故障已经能够正确识别或转换。

截至 Fake LifeObject Repository 行为切片的验收记录：全量 175 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。Fake 用内存中的独立版本记录固定 Port 语义，不表示 PostgreSQL 原子更新、隔离或并发竞争已经得到验证。

截至 LifeObject `draft → active` 状态转换切片的验收记录：全量 178 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。领域测试证明转换本身及失败原子性，不表示 application 已经完成接纳判断或正式保存流程。

截至 Clock Port 与系统实现切片的验收记录：全量 180 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。测试证明真实实现返回当前 UTC 时间、固定测试实现符合接口，不表示用户日期和时区处理已经完成。

截至 ID Generator Port 与 UUID v4 实现切片的验收记录：全量 182 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。测试证明真实实现生成 UUID v4、固定测试实现符合接口，不表示幂等或数据库唯一约束已经完成。

截至 Event 最小创建请求 schema 切片的验收记录：全量 192 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。当前只验证 title、严格类型与额外字段拒绝，不表示完整 Event 请求契约或创建端点已经完成。

截至 Event 草稿候选组装切片的验收记录：全量 195 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。测试证明 application 能注入固定时间和 UUID、构造 unknown 精度的 draft Event，并保留领域拒绝规则；不表示候选已接纳、保存，或正式创建流程已经完成。

截至 Event 候选来源引用切片的验收记录：全量 196 个测试通过，Ruff、格式、mypy 和差异空白检查通过；仍有两条第三方依赖弃用警告。测试证明 application 能把可信的可选输入记录 ID 写入 ObjectSource，缺失时继续保留 None；不表示输入记录本身已经持久化或验证存在。

截至 `InterventionLevel` 切片的验收记录：新增 2 个聚焦测试，全量 198 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试只证明五个固定成员、稳定字符串值和字符串兼容性，不表示路由判断、Registry 或任何 Handler 已实现。

截至 Alpha 0 对象识别结果契约的验收记录：新增 9 个聚焦测试，全量 207 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试只证明三种结果、解释原因和匹配对象组合约束，不表示 Resolver 算法、数据库查询或对象合并已经实现。

截至 Alpha 0 保守 Event Resolver 的验收记录：新增 7 个聚焦测试，全量 214 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明 Port 调用携带可信用户、匹配优先级、同标题澄清、多候选和故障传播，不表示真实数据库查询或正式创建链路已经完成。

截至 Alpha 0 固定 NONE 路由的验收记录：新增 11 个聚焦测试，全量 225 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明 NEW/draft 前置条件、固定 NONE 结果、原因与置信度边界，不表示完整 Router、Registry 或 Handler 已实现。

截至 Alpha 0 NONE Handler 的验收记录：新增 10 个聚焦测试，全量 235 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明保存与忽略结果不变量、NONE/draft 前置条件及 Handler 不激活候选，不表示 Registry、Change Set、确定性校验或持久化已经实现。

截至 Alpha 0 Handler Registry 的验收记录：新增 7 个聚焦测试，全量 242 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明 NONE 固定映射、解析后执行、其他四级缺失错误和外部配置隔离，不表示其余 Handler、输出范围检查或完整业务编排已经实现。

截至 Alpha 0 Handler 输出范围检查的验收记录：新增 5 个聚焦测试，全量 247 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明 NONE 保存与忽略结果可继续、Task 类输出和扩展结果被拒绝、其他级别不能借用 NONE 契约，不表示 Event 接纳校验、Change Set 或持久化已经实现。

截至 Alpha 0 Event 接纳校验的验收记录：新增 13 个聚焦测试，全量 260 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明 unknown 用户输入 draft 可通过，其他日期精度、系统来源、校验前状态变化与忽略分支被安全处理，不表示激活、跨对象校验、事务或持久化已经实现。

截至 Alpha 0 Event 激活编排的验收记录：新增 5 个聚焦测试，全量 265 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明通过结果驱动 domain 激活、拒绝结果不读取 Clock、基础设施与时间错误无部分修改、过时结果不能重复激活，不表示完整创建用例、事务或持久化已经实现。

截至 Alpha 0 Event 内存处理链的验收记录：新增 9 个聚焦测试，全量 274 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境仍有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明五种业务终态、对象识别短路、固定 NEW 处理顺序、忽略与拒绝不读取 Clock，以及匹配、配置和 Clock 故障不被伪装成业务结果；不表示 Repository、事务、幂等、API 或真实数据库已经实现。

截至 Alpha 0 Event 事务保存编排的验收记录：新增 7 个聚焦测试，全量 281 个测试通过，Ruff、格式、mypy 和差异空白检查通过；当前隔离验证环境仍有 1 条 FastAPI／Starlette TestClient 第三方弃用警告。测试证明只有 ACTIVATED 结果进入工作单元、Repository 新增与显式提交的顺序、四种非激活结果不打开事务，以及新增或提交故障会回滚并传播；不表示真实数据库事务、跨表原子写入、幂等或提交结果不确定恢复已经实现。

## 时间语义与当前边界

| 表达 | 应区分的含义 | 当前边界 |
| --- | --- | --- |
| 10 月旅行，日期未定 | 定位到自然月的发生范围 | 可存精度与窗口，不代表整月占用 |
| 未来十天内找一天开会 | 任意发生范围 | 与精度的结构关系待设计，不强塞为 DAY |
| 旅行持续十天 | 持续时长 | 独立表示尚未设计实现，不能冒充候选窗口 |
| 十天后开会 | 相对日期 | 需要参考时间和用户时区；自动解析未实现 |

保留已有基础对象，暂停扩展窗口长度校验。窗口表示可能发生范围，不能直接转换成准确起止时间，也不能直接用于整段占用判断。未知日期不猜测。若后续入口收到尚不能表达的信息，应保留原表达并进行必要澄清；这些保存和澄清机制目前仍未实现，在完成前不能宣称入口支持此类输入。

此前曾有未完成且未调用的 `_validate_date_window` 草稿；本次重构开始前复查时该草稿已不在 event.py 中。窗口形状校验依然未实现，TIME-01 和 TIME-03 保持未完成，不能把草稿消失视为规则已经完成。

## 可追踪待办

以下均为项目待办，不是已承诺日期的版本排期。恢复时机是依赖门槛，不是静默允许跳过的建议。

| 编号 | 状态／优先级 | 工作及影响 | 恢复时机 | 验收条件 |
| --- | --- | --- | --- | --- |
| TIME-01 | 延期，接入时间业务前必须评审 | 区分自然日期精度、任意发生范围、准确时刻与持续时长；暂停新增窗口形状校验，现模型仍可能接受语义不匹配的范围 | 日期标准化、抽取 schema 或 Calendar 占用计算接入前 | 对自然日/月、十天内、持续十天、十天后及混合线索给出无歧义表示；明确缺失信息与错误组合；用户评审后同步 TDD、相关基线和测试 |
| TIME-02 | 未实现，V0.1 待完成 | 原始日期表达、输入参考时间、用户时区的候选上下文及追踪关联；缺失会造成恢复时相对日期漂移 | 自然语言候选保存与恢复前，依赖 TIME-01 | 跨月恢复仍按原参考时间解释；不足不猜测；接纳后所需线索不丢失；日志不保存敏感正文 |
| TIME-03 | 延期，目标版本待评估 | day/month/week/season 窗口生成与匹配；周起点、季节依据待定；不得仅凭天数或枚举名判定 | TIME-01 评审后、相应精度对外宣称支持前 | 覆盖自然日、跨月跨年、闰月天数、周边界和季节依据；缺少依据保留未知；窗口不当成时长或占用 |
| TIME-04 | 未实现，相关入口前完成 | 不支持表达的保留、必要澄清与用户响应；目前不能宣称系统会自动安全澄清 | 输入 application/API 链路接入前 | 模型不能表达的信息不静默丢弃、不虚构、不错误报告成功；用户补充后按最新信息重新校验 |
| TIME-05 | 未实现，相关边界前完成 | 时区名称校验及本地时间标准化，包括时区依据和歧义时刻处理 | 用户本地时间转换与日历集成前 | 合法时区正确转换；非法或未知时区按明确策略处理；覆盖歧义和不存在的当地时间，不猜测 |
| ENG-01 | 未实现，后续维护 | 处理 TestClient 依赖的两条弃用警告；当前测试可通过，警告未屏蔽 | 依赖维护切片 | 评估兼容升级并执行回归，消除原因或记录有依据的保留决定 |

## 其他未完成范围

- Commitment、Goal、Routine 领域实现及 LifeObject 完整状态转换。
- application 用例、API schema、可信身份与来源上下文、错误响应映射。
- PostgreSQL、Repository、Unit of Work、Alembic、并发与幂等实现。
- 完整 Router、其余四个 Handler、通用 Change Set、Plan/Task/依赖/约束/冲突/权限完整流程。
- Fake LLM、Fake Calendar、Action 状态机、Monitor 与重规划闭环。
- 完整 API、数据库和测试策略设计交付物。

以上仍按 PLANS.md 和 mvp-scope.md 推进，不因当前单元测试通过而视为完成。真实购买、邮件发送、OAuth 等原定非目标仍以 mvp-scope.md 为准。

## 切片完成标准

1. 开始前写清问题、范围、文件、正常与反例、验收条件；未决规则不冒充已确认规则。
2. 核心代码由用户优先编写；授权代写时仍须 Review。
3. 必要测试覆盖正常、拒绝、失败及适用的重复路径，静态检查通过；未通过项明确保留，不标记完成。
4. 实现状态和延期项同步更新。产品行为或范围若有调整，按 AGENTS.md 同步相关设计、流程及测试并取得确认。
5. 用户确认后形成清晰的 Git 提交并推送，核实本地与远程分支一致后再开始下一小节。验收后的“继续”先触发这一收尾流程；用户另有明确指示时从其指示。未完成草稿和无关文件不混入已验收交付。推送失败不得报告同步完成或自动强推。
