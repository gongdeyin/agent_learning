# 第 1 周：API 调用与 Prompt 控制

## 目标
熟练使用 OpenAI API，掌握 system/user/assistant 角色、多轮对话管理。
> *注：`structured_output` 和 `intent_classifier` 已移至第 2 周，作为 Function Calling 的前置铺垫。*

## 文件说明

| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day01_02/hello_llm.py` | Read & Run | 第一个 API 请求，理解三个角色 |
| `day01_02/role_experiment.py` | Read & Run | 同一问题 × 三种 system prompt，观察角色影响 |
| `day03_04/temperature_lab.py` | Read & Run | temperature 0→1.5 实验 |
| `day03_04/multi_turn_chat.py` | Hand-type Core | 多轮对话管理，理解 messages 窗口 |
| `day03_04/streaming_basics.py` | Read & Run | Streaming 流式输出：TTFT、逐 chunk、流式拼装（P0 补强） |
| `day05_07/assistant_system_prompt.py` | Read & Run | 设计完整 system prompt |
| `day05_07/cli_assistant.py` | Modify & Break | 命令行个人助理（周末项目） |

## 学习路径

```
day01_02: hello_llm.py → role_experiment.py
day03_04: temperature_lab.py → multi_turn_chat.py (Hand-type Core) → streaming_basics.py
day05_07: assistant_system_prompt.py → cli_assistant.py (周末项目)
```

> **Streaming（P0 补强）**：流式输出是生产 Agent 的"标配"——ChatGPT 的打字机效果
> 依赖它。`streaming_basics.py` 用 3 个实验讲解 `stream=True`、逐 chunk 输出、
> delta 拼装与 TTFT。第 7 周 `streaming_server.py` 会把它升级为 FastAPI 的 SSE 接口。

## 本周 Python 新概念
- `list`、`dict`、`str` 基本操作
- `f-string`（f"...{变量}..."）
- `import` 和 `from ... import`
- `Type Hints`（`: str`、`-> dict`）
- `try/except` 异常处理
- `with open() as f` 文件操作
