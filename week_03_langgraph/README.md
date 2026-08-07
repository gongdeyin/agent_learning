# 第3周: LangGraph — Agent 编排框架

**学习目标:** 从手写 ReAct 循环过渡到用 LangGraph 构建可扩展的多节点 Agent。

---

## 学习路径

```
day01_02: LangChain 高级 API → agent_state.py (状态设计) → basic_graph.py (完整图)
                                                                    │
day05_07 (周末项目): news_agent.py ← search_tools.py + summarizer_node.py
                     checkpoint_tutorial.py (P0 补强: 状态持久化专题)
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
| `day01_02/langchain_quickstart.py` | 用 `create_tool_calling_agent` 快速复现第2周 Agent | 对比手写 ReAct |
| `day03_04/agent_state.py` | 状态定义 + 最小图骨架 | `Annotated[list, operator.add]` |
| `day03_04/basic_graph.py` | 完整 agent+tools 图 | Hand-type Core |
| `day05_07/search_tools.py` | `web_search` + `fetch_page` 工具 | Mock → Tavily 替换 |
| `day05_07/summarizer_node.py` | 总结节点 + token 管理 | MapReduce Reduce 阶段 |
| `day05_07/news_agent.py` | 三节点新闻 Agent | 周末项目 |
| `day05_07/checkpoint_tutorial.py` | Checkpoint 持久化专题（P0 补强） | `MemorySaver` + `thread_id` + SQLite + time-travel |

---

## Checkpoint 持久化（P0 补强）

> 为什么学：没有 Checkpoint，Agent 每次调用都是"失忆的"；有了它才能做多轮记忆、
> 断点续聊、人工审批（interrupt）、回放调试。第 6 周的 `content_team_graph.py`
> 里的人工确认正是基于 Checkpoint 实现的。

```bash
# 三步掌握（无 API Key 也能跑）
python day05_07/checkpoint_tutorial.py

# 想体验 SQLite 磁盘持久化（进程重启后记忆不丢失）
pip install langgraph-checkpoint-sqlite
```

| 概念 | 说明 | 类比 |
|------|------|------|
| `MemorySaver` | 内存持久化，重启丢失 | Redis Session |
| `thread_id` | 会话标识，隔离不同用户/对话 | HTTP Session ID |
| `SqliteSaver` | 磁盘持久化，重启不丢 | MySQL 数据表 |
| `get_state` | 查看某会话当前状态 | 数据库 SELECT |
| `update_state` | 修改状态后重放 | 数据库 UPDATE + ROLLBACK |
| `memory.list` | 列出历史 checkpoint | Git log |

---

## 快速开始

```bash
# 设置 API Key
export OPENAI_API_KEY="your-key-here"

# Day 1-2: LangChain 快速对比
python day01_02/langchain_quickstart.py

# Day 3-4: 手写 StateGraph
python day03_04/agent_state.py
python day03_04/basic_graph.py

# Day 5-7: 新闻 Agent
python day05_07/search_tools.py        # 先测试工具
python day05_07/summarizer_node.py     # 再测试总结
python day05_07/news_agent.py          # 完整运行

# P0 补强: Checkpoint 持久化专题（无需 API Key）
python day05_07/checkpoint_tutorial.py
```

---

## 🔧 Agent 调试技能指南

> Agent 开发中最容易遇到的问题是"不知道 Agent 为什么这样决策"。以下是常用调试方法：

### 1. 状态打印 — 最基础的调试

在每个节点入口打印当前状态：

```python
def agent_node(state: AgentState) -> dict:
    # 调试：打印进入节点时的状态
    print(f"\n{'='*50}")
    print(f"[DEBUG] 进入 agent_node")
    print(f"[DEBUG] 当前消息数: {len(state['messages'])}")
    print(f"[DEBUG] 最后一条消息: {state['messages'][-1].content[:200]}")
    print(f"{'='*50}\n")
    # ... 节点逻辑 ...
```

### 2. Tool calling 失败排查

当 Tool 调用失败时，逐层排查：

```python
# Step 1: 检查 LLM 是否返回了 tool_calls
if hasattr(last_msg, "tool_calls"):
    print(f"[DEBUG] tool_calls: {last_msg.tool_calls}")
else:
    print(f"[DEBUG] LLM 未请求工具调用，回复: {last_msg.content[:200]}")

# Step 2: 检查 tool_call 的 name 是否在 TOOL_MAP 中
for tc in last_msg.tool_calls:
    if tc["name"] not in TOOL_MAP:
        print(f"[ERROR] 未知工具: {tc['name']}，可用工具: {list(TOOL_MAP.keys())}")

# Step 3: 检查参数是否正确
try:
    args = json.loads(tc["arguments"])
    print(f"[DEBUG] 解析后参数: {args}")
except json.JSONDecodeError as e:
    print(f"[ERROR] JSON 解析失败: {e}")
```

### 3. LangGraph 状态流可视化

```python
# 打印状态流转路径
def state_tracer(state: AgentState) -> dict:
    """插入到图中的追踪节点，记录状态变化"""
    print(f"[TRACE] → 当前节点输出 → {state.keys()}")
    return {}

# 将 state_tracer 插入到关键节点之间
# graph.add_node("tracer", state_tracer)
# graph.add_edge("agent", "tracer")
# graph.add_conditional_edges("tracer", router, {...})
```

### 4. LangSmith 追踪（进阶）

生产环境使用 LangSmith 查看完整的 Agent 调用链：
```python
# 在第 7 周会详细介绍
import os
os.environ["LANGCHAIN_TRACING_V2"] = "true"
# 访问 https://smith.langchain.com 查看可视化调用链
```

### 5. 常见调试清单

| 问题 | 排查方向 |
|------|---------|
| Agent 陷入死循环 | 检查 `max_iterations` 限制，观察 tool_calls 是否每次都返回相同工具 |
| 消息历史爆炸 | 检查 State 的 reducer 是否正确，是否需要裁剪窗口 |
| 节点返回格式不对 | 对比 node 的 return 值和 State TypedDict 的字段定义 |
| 条件边路由到错误节点 | 打印路由函数的返回值，确认映射关系 |
| LLM 输出不符合预期 | 降低 temperature=0 排除随机性，检查 system prompt |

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
- [ ] 掌握 Agent 调试的核心方法（状态打印、Tool calling 排查、flow tracer）
- [ ] 能说出 `thread_id` 的作用，以及为什么 Checkpoint 是"记忆"的基础
- [ ] 能手写 `compile(checkpointer=MemorySaver())` + 带 thread 的 invoke
- [ ] 会用 `get_state` / `update_state` 做 time-travel 调试
