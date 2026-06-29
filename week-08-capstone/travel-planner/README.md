# 旅行规划师 Agent — Travel Planner Agent

**一句话描述:** 多步骤旅行规划 Agent，自动编排行程、计算预算、预订建议。

---

## 🎯 项目定位

适合对 Plan-and-Execute 模式感兴趣的学习者。项目涉及较多外部 API 调用，能深入理解 Agent 工具编排。

---

## 📁 建议目录结构

```
travel-planner/
├── README.md
├── requirements.txt
├── agent_graph.py              # 主 Agent 图
├── agents/
│   ├── planner.py              # Planner Agent (制定行程)
│   ├── budget_manager.py       # 预算管理 Agent
│   └── itinerary_writer.py     # 行程生成 Agent
├── tools/
│   ├── flight_search.py        # 机票搜索 (Mock → Skyscanner API)
│   ├── hotel_search.py         # 酒店搜索 (Mock → Booking API)
│   ├── attraction_search.py    # 景点搜索
│   ├── weather_check.py        # 天气查询
│   └── budget_calculator.py    # 预算计算
├── memory/
│   ├── user_preferences.py     # 用户偏好 (KV 存储)
│   └── travel_knowledge.py     # 旅行知识库 (RAG)
└── api/
    └── server.py               # FastAPI
```

---

## 🔄 状态图设计

```
START → planner → executor ⇄ tools → budget_checker → itinerary_writer → END
                            ↑ 失败时    │ (超预算?)
                            └───────────┘
```

---

## 核心流程

1. **Planner**: 接收目的地+日期+预算 → 输出 JSON 计划
2. **Executor**: 按计划搜索机票、酒店、景点
3. **Budget Checker**: 总费用是否在预算内？超了则调整
4. **Itinerary Writer**: 生成完整 Markdown 行程 + 预算明细表

---

## 关键挑战

- 外部 API 的 mock 到真切换 (用 Strategy 模式)
- 多约束优化 (预算、时间、偏好的平衡)
- 错误处理 (API 故障时的降级策略)

---

## 📝 交付物

- [ ] 可运行的 `agent_graph.py`
- [ ] 4+ 搜索工具的完整实现
- [ ] JSON 格式的行程计划
- [ ] 5 个不同目的地的测试用例
- [ ] README + Demo
