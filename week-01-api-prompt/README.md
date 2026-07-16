# 第 1 周：API 调用与 Prompt 控制

## 目标
熟练使用 OpenAI API，掌握 system/user/assistant 角色、多轮对话管理。
> *注：`structured_output` 和 `intent_classifier` 已移至第 2 周，作为 Function Calling 的前置铺垫。*

## 文件说明

| 文件 | 学习方式 | 说明 |
|------|---------|------|
| `day01-02/hello_llm.py` | Read & Run | 第一个 API 请求，理解三个角色 |
| `day01-02/role_experiment.py` | Read & Run | 同一问题 × 三种 system prompt，观察角色影响 |
| `day03-04/temperature_lab.py` | Read & Run | temperature 0→1.5 实验 |
| `day03-04/multi_turn_chat.py` | Hand-type Core | 多轮对话管理，理解 messages 窗口 |
| `day05-07/assistant_system_prompt.py` | Read & Run | 设计完整 system prompt |
| `day05-07/cli_assistant.py` | Modify & Break | 命令行个人助理（周末项目） |

## 学习路径

```
day01-02: hello_llm.py → role_experiment.py
day03-04: temperature_lab.py → multi_turn_chat.py (Hand-type Core)
day05-07: assistant_system_prompt.py → cli_assistant.py (周末项目)
```

## 本周 Python 新概念
- `list`、`dict`、`str` 基本操作
- `f-string`（f"...{变量}..."）
- `import` 和 `from ... import`
- `Type Hints`（`: str`、`-> dict`）
- `try/except` 异常处理
- `with open() as f` 文件操作
