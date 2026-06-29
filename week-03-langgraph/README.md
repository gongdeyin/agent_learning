# 第3周: LangGraph — Agent 编排框架

**学习目标:** 从手写 ReAct 循环过渡到用 LangGraph 构建可扩展的多节点 Agent。

---

## 学习路径

```
day01-02: LangChain 高级 API → agent_state.py (状态设计) → basic_graph.py (完整图)
                                                                    │
day05-07 (周末项目): news_agent.py ← search_tools.py + summarizer_node.py
```

---

## 核心概念

| 概念 | LangGraph | Java 类比 | JavaScript 类比 |
|------|-----------|-----------|-----------------|
| **State** | `TypedDict + Annotated` | `Record / DTO` | `Redux State / interface` |
| **Node** | 处理函数 `state → update` | `StateHandler` | `async (ctx, event)` |
| **Edge** | 普通转移 `A → B` | `Transition` | `on: { EVENT: 'target' }` |
| **Conditional Edge** | 路由函数 `state → "next"` | `Guard + ChoiceState` | `cond: (ctx) => "target"` |
| **Graph** | `StateGraph.compile()` | `StateMachineFactory` | `createMachine(config)` |

---

## 文件说明

| 文件 | 内容 | 重点 |
|------|------|------|
| `day01-02/langchain_quickstart.py` | 用 `create_tool_calling_agent` 快速复现第2周 Agent | 对比手写 ReAct |
| `day03-04/agent_state.py` | 状态定义 + 最小图骨架 | `Annotated[list, operator.add]` |
| `day03-04/basic_graph.py` | 完整 agent+tools 图 | Hand-type Core |
| `day05-07/search_tools.py` | `web_search` + `fetch_page` 工具 | Mock → Tavily 替换 |
| `day05-07/summarizer_node.py` | 总结节点 + token 管理 | MapReduce Reduce 阶段 |
| `day05-07/news_agent.py` | 三节点新闻 Agent | 周末项目 |

---

## 快速开始

```bash
# 设置 API Key
export OPENAI_API_KEY="your-key-here"

# Day 1-2: LangChain 快速对比
python day01-02/langchain_quickstart.py

# Day 3-4: 手写 StateGraph
python day03-04/agent_state.py
python day03-04/basic_graph.py

# Day 5-7: 新闻 Agent
python day05-07/search_tools.py        # 先测试工具
python day05-07/summarizer_node.py     # 再测试总结
python day05-07/news_agent.py          # 完整运行
```

---

## 关键洞察

1. **StateGraph vs 手写循环:** StateGraph 把"下一步做什么"的决策从 while 循环中提取到条件边，代码更模块化。
2. **Annotated 的 reducer:** `operator.add` 确保消息历史累积而非覆盖——这是记忆的基础。
3. **ToolNode:** LangGraph 内置的工具执行器，自动处理 `tool_calls` 解析和执行。
4. **多节点扩展:** 从 agent+tools 两节点扩展到 agent+tools+summarizer 三节点，只需加节点和边，不需要改核心逻辑。

---

## 复习检查

- [ ] 能解释 `Annotated[list, operator.add]` 的作用
- [ ] 能手动画出 agent ↔ tools 循环图
- [ ] 能说出条件边和普通边的区别
- [ ] 能独立添加新节点到图中
- [ ] 理解 ToolNode 内部做了什么
