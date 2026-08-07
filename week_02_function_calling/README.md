# 第 2 周：手写 Function Calling 循环 ⭐ 最重要的一周

## 目标
不依赖任何框架，从零实现 ReAct 循环，彻底搞懂 Agent 工具调用流程。
> *注：`structured_output` 和 `intent_classifier` 从第 1 周移入，作为 Tool Schema 的前置知识。*

## 学习路径

```
day01_02: structured_output.py → intent_classifier.py → tool_schema.py → first_tool_call.py
                         ↓ 前置铺垫                    ↓ 核心开始
day03_04: react_loop.py (Hand-type Core) → multi_tool_chain.py
day05_07: robust_agent.py → parallel_tools.py → search_and_calculate.py (周末检验)
          → mcp_intro.py (P1 补强: MCP 协议)
```

## 文件说明

### Day 1-2：前置知识 + 工具定义
| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day01_02/structured_output.py` | Read & Run | 强制 JSON 输出（Tool Schema 的前置知识） |
| `day01_02/intent_classifier.py` | Read & Run | 意图识别器（Agent 路由的基础） |
| `day01_02/tool_schema.py` | Read & Run | 工具 JSON Schema 定义 + 实际函数实现 |
| `day01_02/first_tool_call.py` | Read & Run | 第一次带 tools 的 API 调用 |

### Day 3-4：核心 ReAct 循环
| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day03_04/react_loop.py` | **Hand-type Core** | ReAct 循环——Agent 的"心跳" |
| `day03_04/multi_tool_chain.py` | Read & Run | 一次提问自动串联多个工具 |

### Day 5-7：工程增强 + 周末检验
| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day05_07/robust_agent.py` | Read & Run | 错误处理 + 循环控制 |
| `day05_07/parallel_tools.py` | Read & Run | 用 asyncio 并行执行工具 |
| `day05_07/search_and_calculate.py` | Modify & Break | 多步推理周末检验 |
| `day05_07/mcp_intro.py` | Read & Run | MCP 协议入门：JSON-RPC 握手 + 纯标准库实现（P1 补强） |
| `day05_07/mcp_intro_sdk.py` | Read & Run | MCP 官方 SDK：一行装饰器注册工具（需 `pip install mcp`） |

---

## MCP 协议（P1 补强）

> 为什么学：Function Calling 是"模型 ↔ 单个服务"的私有协议；MCP 是"Agent ↔ 任意
> 工具/数据源"的开放标准（像 USB-C 一样即插即用）。2025 年起所有主流 Agent 框架
> 都在向 MCP 靠拢，`tools/list` 返回的 `inputSchema` 就是你已学会的 Tool Schema。

```bash
# 无依赖，直接跑（Part 2 用纯标准库模拟完整握手/发现/调用会话）
python day05_07/mcp_intro.py

# 体验官方 SDK（可选）
pip install mcp
python week_02_function_calling/day05_07/mcp_intro_sdk.py
```

| 概念 | 说明 | 类比 |
|------|------|------|
| `initialize` | 握手，约定协议版本 | HTTP TLS 握手 / 登录鉴权 |
| `tools/list` | 工具自我描述 | OpenAPI schema / WSDL |
| `tools/call` | 执行工具 | REST 业务请求 |
| stdio / SSE 传输 | 进程间通信方式 | 命令行管道 / HTTP 长连接 |

> **已学会一半**：MCP 的 `inputSchema` 与第 2 周 `tool_schema.py` 的 TOOLS 定义
> 结构完全一致。本教程补上协议层，你的知识就闭环了。

## 本周 Python 新概念
- `json.loads()` / `json.dumps()` JSON 序列化
- `response_format={"type": "json_object"}` 结构化输出
- `match-case` 模式匹配（需 Python 3.10+）
- `sys.path.insert()` 动态导入路径
- `**args` dict 解包为关键字参数
- `hasattr()` 检查对象属性
- `asyncio` + `async/await` 异步编程
- 自定义 Exception 类
