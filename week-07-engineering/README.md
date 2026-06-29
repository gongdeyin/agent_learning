# 第7周: Engineering — Agent 工程化

**学习目标:** 把 Agent 从"能跑的脚本"变成"可部署的服务"——日志、评估、安全、API、UI。

---

## 工程化五大支柱

```
┌──────────────────────────────────────────────────────────────┐
│                    Agent Engineering                          │
├──────────┬──────────┬──────────┬──────────┬─────────────────┤
│ 可观测性  │  评估    │  安全    │  API     │   UI            │
├──────────┼──────────┼──────────┼──────────┼─────────────────┤
│LangSmith │EvalSuite │Guardrail │FastAPI   │ Gradio          │
│Local Log │LLM-Judge │输入/输出  │REST API  │ ChatInterface   │
│追踪+指标 │关键词+LLM│过滤      │会话管理  │ 多Tab界面        │
└──────────┴──────────┴──────────┴──────────┴─────────────────┘
```

---

## 学习路径

```
day01-02: langsmith_trace.py → local_logger.py
day03-04: eval_suite.py
day05-07: guardrail_node.py → fastapi_server.py → gradio_ui.py
```

---

## 文件说明

| 文件 | 内容 | 关键概念 |
|------|------|---------|
| `day01-02/langsmith_trace.py` | LangSmith 追踪配置 | 可观测性 |
| `day01-02/local_logger.py` | 本地 JSON 日志系统 | 结构化日志 |
| `day03-04/eval_suite.py` | Agent 评估框架 | LLM-as-Judge |
| `day05-07/guardrail_node.py` | 安全过滤节点 | 输入/输出安全 |
| `day05-07/fastapi_server.py` | REST API 服务 | 生产化部署 |
| `day05-07/gradio_ui.py` | Web 交互界面 | 可视化交互 |

---

## 快速开始

```bash
# Day 1-2: 可观测性
python day01-02/langsmith_trace.py
python day01-02/local_logger.py

# Day 3-4: 评估
python day03-04/eval_suite.py

# Day 5-7: 安全 + 部署
python day05-07/guardrail_node.py
pip install fastapi uvicorn
python day05-07/fastapi_server.py      # 启动 REST API
pip install gradio
python day05-07/gradio_ui.py           # 启动 Web UI
```

---

## 关键洞察

1. **可观测性 ≠ 可有可无:** 没有日志和追踪，Agent 就是黑盒——出问题无法排查。
2. **评估要自动化:** 每次改 prompt 或换模型后跑一遍 eval，防止回退。
3. **安全是分层的:** 输入过滤 + 输出过滤 + 权限控制 = 三层防护。
4. **API + UI = 完整产品:** API 给程序调用，UI 给人类使用，两者缺一不可。

---

## 复习检查

- [ ] 能配置 LangSmith 并查看完整的 Agent 调用链
- [ ] 能实现本地 JSON 结构化日志
- [ ] 能设计至少 5 个 Agent 评估用例
- [ ] 理解 Prompt Injection 和输出过滤的基本策略
- [ ] 能用 FastAPI 把 Agent 封装为 REST API
- [ ] 能用 Gradio 给 Agent 搭建 Web 界面
