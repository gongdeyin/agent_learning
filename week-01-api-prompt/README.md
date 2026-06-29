# 第 1 周：API 调用与 Prompt 控制

## 目标
熟练使用 OpenAI API，掌握 system/user/assistant 角色、结构化输出、多轮对话管理。

## 文件说明

| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day01-02/hello_llm.py` | Read & Run | 第一个 API 请求，理解三个角色 |
| `day01-02/role_experiment.py` | Read & Run | 同一问题 × 三种 system prompt，观察角色影响 |
| `day03-04/temperature_lab.py` | Read & Run | temperature 0→1.5 实验 |
| `day03-04/multi_turn_chat.py` | Hand-type Core | 多轮对话管理，理解 messages 窗口 |
| `day03-04/structured_output.py` | Read & Run | 强制 JSON 输出 |
| `day03-04/intent_classifier.py` | Read & Run | 意图识别器（Agent 路由的基础） |
| `day05-07/assistant_system_prompt.py` | Read & Run | 设计完整 system prompt |
| `day05-07/cli_assistant.py` | Modify & Break | 命令行个人助理（周末项目） |

## 本周 Python 新概念
- `list`、`dict`、`str` 基本操作
- `f-string`（f"...{变量}..."）
- `import` 和 `from ... import`
- `Type Hints`（`: str`、`-> dict`）
- `try/except` 异常处理
- `with open() as f` 文件操作
- `match-case`（需 3.10+）
