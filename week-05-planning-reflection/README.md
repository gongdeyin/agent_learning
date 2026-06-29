# 第5周: Planning & Reflection — 让 Agent 学会思考和自我审查

**学习目标:** 从"边想边做"的 ReAct 模式过渡到"先计划后执行 + 自我审查"的高级模式。

---

## 两种 Agent 范式对比

| 维度 | ReAct Agent | Plan-and-Execute Agent | Reflective Agent |
|------|------------|----------------------|------------------|
| 思考方式 | 边想边做 (交错) | 先想后做 (分离) | 做完再检查 |
| 步骤来源 | 每步实时决策 | 预生成计划 | 审查后修正 |
| 适用场景 | 简单问答 | 多步任务 | 高准确率要求 |
| 缺点 | 缺乏全局视角 | 计划可能过时 | 增加延迟 |
| 核心机制 | while loop + tool calling | JSON plan → step-by-step | Reflect → Revise → Repeat |

---

## 学习路径

```
day01-02: planner_node.py → plan_execute_agent.py
day03-04: reflective_agent.py
day05-07: sqlite_tools.py → data_analyst_agent.py (周末项目)
```

---

## 文件说明

| 文件 | 内容 | 核心概念 |
|------|------|---------|
| `day01-02/planner_node.py` | Pydantic + JSON 计划生成 | Structured Output |
| `day01-02/plan_execute_agent.py` | Planner → Executor → Reporter | 三阶段流水线 |
| `day03-04/reflective_agent.py` | Executor → Reflector ⇄ Executor | Self-Reflection 循环 |
| `day05-07/sqlite_tools.py` | 安全 SQL + 示例数据库 | 最小权限原则 |
| `day05-07/data_analyst_agent.py` | 完整数据分析流水线 | 周末项目 |

---

## 快速开始

```bash
# Day 1-2: Plan-and-Execute
python day01-02/planner_node.py
python day01-02/plan_execute_agent.py    # 需要 OPENAI_API_KEY

# Day 3-4: Reflection
python day03-04/reflective_agent.py      # 需要 OPENAI_API_KEY

# Day 5-7: 数据分析
python day05-07/sqlite_tools.py          # 不需要 API
python day05-07/data_analyst_agent.py    # 需要 OPENAI_API_KEY
```

---

## 关键洞察

1. **Plan-and-Execute 的优势:** 全局规划 → 避免"见树不见林"，适合有明确步骤的任务。
2. **Reflection 的价值:** 多一次检查可能减少一次错误。成本增加 30%，但准确率提升 20-50%。
3. **结构化输出 (JSON) 是关键:** Planner 必须输出可解析的计划，不能是自由文本。
4. **安全第一:** 给 Agent 的数据库工具必须只读，SQL 必须验证——不能让 LLM 执行 `DROP TABLE`。

---

## 复习检查

- [ ] 能画出 Plan-and-Execute 的三个阶段
- [ ] 理解为什么需要结构化输出 (JSON) 而非自由文本计划
- [ ] 能解释 Reflection 循环的终止条件设计
- [ ] 会写 SQL 安全验证 (只允许 SELECT + 禁止关键词)
- [ ] 能说出 P&E Agent vs ReAct Agent 至少 3 个区别
