# 第7周: Engineering — Agent 工程化

**学习目标:** 把 Agent 从"能跑的脚本"变成"可部署的服务"——日志、评估、安全、API。
> *注：Gradio UI 已移至第 8 周大项目，作为可选加分项。本周聚焦于可观测性、评估、安全和 API 四大核心。*

---

## 工程化四大支柱

```
┌──────────────────────────────────────────────────────┐
│                 Agent Engineering                     │
├──────────┬──────────┬──────────┬─────────────────────┤
│ 可观测性  │  评估    │  安全    │  API                │
├──────────┼──────────┼──────────┼─────────────────────┤
│LangSmith │EvalSuite │Guardrail │FastAPI              │
│Local Log │LLM-Judge │输入/输出  │REST API             │
│追踪+指标 │关键词+LLM│过滤      │会话管理              │
└──────────┴──────────┴──────────┴─────────────────────┘
```

---

## 学习路径

```
day01_02: langsmith_trace.py → local_logger.py
day03_04: eval_suite.py
day05_07: guardrail_node.py → fastapi_server.py
```

---

## 文件说明

| 文件 | 内容 | 关键概念 |
|------|------|---------|
| `day01_02/langsmith_trace.py` | LangSmith 追踪配置 | 可观测性 |
| `day01_02/local_logger.py` | 本地 JSON 日志系统 | 结构化日志 |
| `day03_04/eval_suite.py` | Agent 评估框架 | LLM-as-Judge |
| `day05_07/guardrail_node.py` | 安全过滤节点 | 输入/输出安全 |
| `day05_07/fastapi_server.py` | REST API 服务 | 生产化部署 |

---

## 快速开始

```bash
# Day 1-2: 可观测性
python day01_02/langsmith_trace.py
python day01_02/local_logger.py

# Day 3-4: 评估
python day03_04/eval_suite.py

# Day 5-7: 安全 + API
python day05_07/guardrail_node.py
pip install fastapi uvicorn
python day05_07/fastapi_server.py      # 启动 REST API
```

---

## 关键洞察

1. **可观测性 ≠ 可有可无:** 没有日志和追踪，Agent 就是黑盒——出问题无法排查。
2. **评估要自动化:** 每次改 prompt 或换模型后跑一遍 eval，防止回退。
3. **安全是分层的:** 输入过滤 + 输出过滤 + 权限控制 = 三层防护。
4. **API 是产品的门面:** 好的 API 设计让 Agent 可以被任何前端调用。

---

## 复习检查

- [ ] 能配置 LangSmith 并查看完整的 Agent 调用链
- [ ] 能实现本地 JSON 结构化日志
- [ ] 能设计至少 5 个 Agent 评估用例
- [ ] 理解 Prompt Injection 和输出过滤的基本策略
- [ ] 能用 FastAPI 把 Agent 封装为 REST API
