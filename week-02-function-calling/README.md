# 第 2 周：手写 Function Calling 循环 ⭐ 最重要的一周

## 目标
不依赖任何框架，从零实现 ReAct 循环，彻底搞懂 Agent 工具调用流程。

## 文件说明

| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day01-02/tool_schema.py` | Read & Run | 工具 JSON Schema 定义 + 实际函数实现 |
| `day01-02/first_tool_call.py` | Read & Run | 第一次带 tools 的 API 调用 |
| `day03-04/react_loop.py` | **Hand-type Core** | ReAct 循环——Agent 的"心跳" |
| `day03-04/multi_tool_chain.py` | Read & Run | 一次提问自动串联多个工具 |
| `day05-07/robust_agent.py` | Read & Run | 错误处理 + 循环控制 |
| `day05-07/parallel_tools.py` | Read & Run | 用 asyncio 并行执行工具 |
| `day05-07/search_and_calculate.py` | Modify & Break | 多步推理周末检验 |

## 本周 Python 新概念
- `sys.path.insert()` 动态导入路径
- `**args` dict 解包为关键字参数
- `hasattr()` 检查对象属性
- `asyncio` + `async/await` 异步编程
- 自定义 Exception 类
