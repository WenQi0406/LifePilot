# LifePilot V0.1 Scope

## 1. Product slice

```text
Natural Language Input
→ LifeObject Extraction
→ Entity Resolution
→ Intervention Decision
→ Dedicated Handler
→ Change Set
→ Deterministic Validation
→ Internal Persistence / Proposed Action
```

## 2. In scope

1. Event、Commitment、Goal、Routine 抽取。
2. exact/day/week/month/season/unknown 日期精度。
3. 新建、更新、取消和基础去重。
4. 五级 Intervention Decision。
5. 五个独立 Handler 的产品行为。
6. Plan、PlanVersion、Milestone、Task、Reminder。
7. Hard/Soft Constraint。
8. finish-to-start Dependency 与 DAG 校验。
9. 基础 Calendar 和 Task Deadline Conflict。
10. 内部 Calendar Provider Port 与测试替身。
11. Permission Policy 与 Action 状态机。
12. Calendar create/update 的 Proposed Action 和审批模拟。
13. 时间型 Trigger、Routine recurrence、内部 Task 状态变化。
14. Audit Log。
15. REST API、PostgreSQL、迁移和自动化测试。

Alpha 0 的对象识别先采用保守子集：可信输入记录已经关联同一用户的 Event 时可以识别明确重复；标题相同但缺少身份依据时不得自动合并，应进入澄清。该子集用于安全贯通首条链路，不删除 V0.1 对更新、取消、基础去重和完整 Entity Resolution 的要求。

## 3. Out of scope

- 真实 Gmail 发送。
- 自动购买、支付、预订和取消预订。
- 商品价格监控。
- 实时天气和航班状态。
- 真实 Google OAuth 和生产 Calendar 同步。
- 高级 Goal Conflict 优化。
- 复杂多 Agent。
- 完整 MCP。
- Vector Memory。
- Voice、Mobile App。
- 自动执行不可逆 Action。

## 4. Calendar scope clarification

V0.1 必须定义 Calendar Port、读取事件、查找空闲时间、发现冲突，并能生成创建/修改事件的 Proposed Action。真实 Google Calendar OAuth 和远程写入进入 V0.2。这样 V0.1 可以完整验证领域流程和权限，不被外部集成阻塞。

## 5. Acceptance criteria

1. 输入“下周一是结婚纪念日”产生 Event，并保留正确日期精度。
2. 输入“三个月内找到工作”产生 Goal。
3. 输入“每三个月换一次滤芯”产生 Routine 和 next_due_at。
4. 更新已有旅行日期时，不重复创建第二个 Trip。
5. 取消 Event 时，系统列出相关 Task/Reminder/Action 并请求级联确认。
6. 明确提醒请求路由到 REMINDER，不生成多任务 Plan。
7. 单步责任路由到 SIMPLE_TASK，默认生成一个 Task。
8. 婚礼准备等场景路由到 PREPARATION_PLAN 并生成有序任务。
9. 长期求职目标路由到 FULL_WORKFLOW 并生成 Milestone。
10. 循环 Dependency 被拒绝。
11. 违反 Hard Constraint 的 Change Set 不得持久化为有效计划。
12. Calendar 时间重叠能被检测。
13. 涉及实质性取舍时返回用户决策请求。
14. Level 1 Suggestion 不进入外部 Action 执行状态。
15. Level 3 Action 未批准时不能进入 EXECUTING。
16. Action 参数变化后，旧批准失效并标记原 Action 为 OBSOLETE。
17. 重复执行同一个幂等 Action 不产生重复外部对象。
18. Monitor 未检测到有效变化时不触发 Replan。
19. Routine 完成后计算下一次到期时间。
20. 所有 Action 状态变化写入 Audit Log。
21. 新 LifeObject 先为 draft，对象本身通过当前适用校验且无阻止其成立的未决取舍后，转为 active 并正式保存；active 不代表计划完成或 Action 获批执行。
22. “下个月旅行”保留 month 精度，缺少具体日期本身不阻止接纳；后续精确排期需要澄清。
23. 新对象本身待用户决定时，只保存候选快照和决策记录，不生成正式 active 对象；已有对象修改待确认时，原值和状态不变。恢复处理必须重新读取和校验。
24. 已明确且能独立成立的 Event 可被接纳，关联准备计划继续等待决定；不可分割 Change Set 中任一必需部分未通过时，不得部分应用。
25. 重规划候选生成、失败或等待决定时不创建正式 PlanVersion、不切换当前版本；确定采用后，版本内容、前版引用、变更原因和当前版本指针原子保存，提交失败无部分切换，旧版本及候选历史保留。

26. 重规划沿用仍属同一工作的 Task ID，不复制已完成任务为新待办或重置完成状态；各版本保留独立的任务内容、时间及依赖快照，后续修改不覆盖旧安排。
27. 实质改变的工作新建 Task 并记录替代关系；不再需要的任务按规则取消而不删除；进行中任务的取消或重大修改须由用户决定，候选未采用前不改变已有任务。

以上新增验收项须在实现阶段补充领域与集成自动化测试，当前设计阶段的文档检查不代表这些行为已验证。

## 6. V0.1 definition of done

- 全部 Acceptance Criteria 有自动化测试或明确的集成测试替身。
- API schema、数据库 schema 和领域状态一致。
- 示例数据可以跑通至少四条端到端场景。
- 未经批准的外部写 Action 不可能通过公开服务接口执行。
- README 能让新开发者在本地启动服务和测试。
