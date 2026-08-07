# 第6周: Multi-Agent — 多 Agent 协作

**学习目标:** 从单 Agent 过渡到多 Agent 系统，理解 Agent 间的分工、通信和协作模式。

---

## 三种协作模式

```
┌──────────────────────────────────────────────────────────────┐
│                      Multi-Agent Patterns                     │
├──────────────────┬───────────────────┬───────────────────────┤
│  顺序协作         │   辩论模式          │   团队协作             │
│  (Pipeline)      │   (Debate)         │   (Team)              │
├──────────────────┼───────────────────┼───────────────────────┤
│ A → B → C → D    │ A ⇄ B (多轮)       │ R → A → W → V → END  │
│ 各Agent依次处理   │ 互相看到对方输出    │ 有 interrupt 人工确认  │
├──────────────────┼───────────────────┼───────────────────────┤
│ 适用: 流水线任务  │ 适用: 需要多视角    │ 适用: 复杂内容创作     │
│ 如: 搜索→分析→写  │ 如: 红队/蓝队      │ 如: 编辑部工作流       │
└──────────────────┴───────────────────┴───────────────────────┘
```

> **第 4 种模式（P1 补强）：Manager-Worker 分层管理** — 领导拆解任务、动态分发给
> N 个 Worker 并行执行、Supervisor 汇总。生产环境最常见的架构，见 `day05_07/manager_worker.py`。

---

## 学习路径

```
day01_02: two_agent_graph.py (双 Agent 基础)
day03_04: sequential_collab.py → debate_agent.py
day05_07: content_team/* → content_team_graph.py (周末项目)
          → manager_worker.py (P1 补强: Manager-Worker 分层模式)
```

---

## 文件说明

| 文件 | 内容 | 关键概念 |
|------|------|---------|
| `day01_02/two_agent_graph.py` | Researcher + Analyst 双 Agent | 不同工具、不同 prompt |
| `day03_04/sequential_collab.py` | 顺序协作 + Reviewer 审查 | 流水线模式 |
| `day03_04/debate_agent.py` | 辩论模式 (3 轮 + 主持人) | 对抗性协作 |
| `day05_07/content_team/researcher.py` | 研究员 Agent | 带搜索工具 |
| `day05_07/content_team/analyst.py` | 分析师 Agent | 纯推理，无工具 |
| `day05_07/content_team/writer.py` | 作家 Agent | 多风格写作 |
| `day05_07/content_team/reviewer.py` | 审校 Agent | 质量把关 |
| `day05_07/content_team_graph.py` | 团队编排 + interrupt | 人工确认 |
| `day05_07/manager_worker.py` | Manager-Worker 分层模式（P1 补强） | Send API 动态分发 |

---

## Manager-Worker 分层模式（P1 补强）

> 为什么学：团队模式适合"固定流程"，而真实生产任务（如"给我写一份市场报告"）
> 需要**先拆解、再并行、后汇总**——这正是 Manager-Worker 的分工思想。

```bash
# 无 API Key 也能跑（模拟 LLM 演示完整流程）
python day05_07/manager_worker.py
```

**核心机制 — Send API（动态分发）**：

```python
from langgraph.types import Send

def route_to_workers(state):        # 条件边函数
    return [Send("worker", t) for t in state["tasks"]]  # N 个并行分支

workflow.add_conditional_edges("manager", route_to_workers, ["worker"])
```

| 概念 | 说明 | 类比 |
|------|------|------|
| Manager 节点 | 读懂任务 + 拆解子任务 | 项目经理 |
| `Send(t, arg)` | 把一个子任务发到 worker 节点 | `CompletableFuture.submit()` |
| Worker 节点 | 并行执行单个子任务 | 业务 Service |
| Supervisor 节点 | 收敛汇总所有 Worker 结果 | 主线程 join() |
| 动态数量 | 拆几个任务 = 几个分支 | 线程池按需扩容 |

---

## 快速开始

```bash
# Day 1-2: 双 Agent
python day01_02/two_agent_graph.py

# Day 3-4: 协作模式
python day03_04/sequential_collab.py
python day03_04/debate_agent.py

# Day 5-7: 内容团队
python day05_07/content_team_graph.py

# P1 补强: Manager-Worker 分层模式（无 API Key 可跑）
python day05_07/manager_worker.py
```

---

## 关键洞察

1. **多 Agent ≠ 多 LLM 调用:** 关键是不同 prompt + 不同工具 = 不同"人格"。
2. **顺序 vs 辩论 vs 团队:** 选模式看任务——流水线适合确定流程，辩论适合权衡决策，团队适合复杂产出。
3. **interrupt 是生产级必备:** 完全自主的 Agent 有风险，关键节点应该有人工确认。
4. **成本线性增长:** N 个 Agent = N 倍的 LLM 调用成本，要权衡质量和成本。

---

## 复习检查

- [ ] 能画出双 Agent (researcher+analyst) 的图结构
- [ ] 理解顺序协作和辩论模式的区别和适用场景
- [ ] 能解释 interrupt 节点的工作原理
- [ ] 知道如何控制辩论的轮数 (防止死循环)
- [ ] 能独立添加一个新 Agent 到内容团队中
- [ ] 能解释 Manager-Worker 与团队/辩论模式的区别
- [ ] 会用 `Send` API 实现任务动态分发（拆 N 个任务 = N 个并行分支）
