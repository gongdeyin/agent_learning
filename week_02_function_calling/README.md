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

## 本周 Python 新概念
- `json.loads()` / `json.dumps()` JSON 序列化
- `response_format={"type": "json_object"}` 结构化输出
- `match-case` 模式匹配（需 Python 3.10+）
- `sys.path.insert()` 动态导入路径
- `**args` dict 解包为关键字参数
- `hasattr()` 检查对象属性
- `asyncio` + `async/await` 异步编程
- 自定义 Exception 类
