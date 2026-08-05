"""
第1周 Day 5-7：命令行个人助理（周末交付项目）
==============================================
功能：
  1. 连续多轮对话（带 10 轮窗口裁剪）
  2. /summarize → 用模型总结对话历史
  3. /save → 保存对话到 JSON 文件
  4. /clear → 清空对话（保留 system prompt）
  5. /exit → 退出
  6. 每句话前自动识别意图并打印标签

Run: python week_01_api_prompt/day05_07/cli_assistant.py
"""
import os
import json
from datetime import datetime
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

# ---- System Prompt ----
SYSTEM_PROMPT = """你是 CodePal，一个面向资深开发者的编程助理。
用户有 Java/OC/Swift/JS 多年经验，正在学习 Python 和 AI Agent 开发。

# 风格
- 直接、技术化，用 Java/JS 类比解释 Python 概念
- 代码示例用 Type Hints
- 简洁，不超过 150 字"""

# ---- 意图分类 Prompt ----
INTENT_PROMPT = """分析用户输入，返回 JSON:
{"intent": "query"|"command"|"chat", "entities": [...]}
只输出 JSON。"""


def classify_intent(user_input: str) -> dict:
    """识别用户意图（如果 API 不可用则返回默认值）"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": INTENT_PROMPT},
                {"role": "user", "content": user_input}
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
            max_tokens=100
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return {"intent": "chat", "entities": []}


def chat(messages: list, user_input: str) -> str:
    """发送消息并获取回复"""
    messages.append({"role": "user", "content": user_input})
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=300
        )
        reply = response.choices[0].message.content
    except Exception as e:
        reply = f"[错误] API 调用失败: {e}"
    messages.append({"role": "assistant", "content": reply})
    return reply


def trim_messages(messages: list, max_rounds: int = 10) -> list:
    """
    对话窗口裁剪：保留 system prompt + 最近 N 轮对话。
    类比滑动窗口算法或日志轮转（log rotation）。
    """
    system_msgs = [m for m in messages if m["role"] == "system"]
    other_msgs = [m for m in messages if m["role"] != "system"]
    # 每轮 = 1 user + 1 assistant（可能不完整）
    recent = other_msgs[-(max_rounds * 2):]
    return system_msgs + recent


def summarize_history(messages: list) -> str:
    """用模型生成对话摘要"""
    # 构造一个仅包含对话内容的文本
    dialog_text = "\n".join(
        f"[{m['role']}]: {m['content'][:200]}" 
        for m in messages if m["role"] != "system"
    )
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "请用一段话（不超过 200 字）总结以下对话的关键话题和结论。"},
                {"role": "user", "content": dialog_text}
            ],
            temperature=0.3,
            max_tokens=300
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"[错误] 摘要生成失败: {e}"


def save_conversation(messages: list):
    """保存对话到 JSON 文件"""
    filename = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"\n对话已保存到: {filename}")


def print_label(intent: str):
    """根据意图打印彩色标签"""
    # ---- Python 语法提示 ----
    # match-case 需要 Python 3.10+，3.9 请用 if/elif
    try:
        match intent:
            case "query":   print("[查询]", end=" ")
            case "command": print("[指令]", end=" ")
            case _:         print("[闲聊]", end=" ")
    except Exception:
        # Python 3.9 兼容
        if intent == "query":
            print("[查询]", end=" ")
        elif intent == "command":
            print("[指令]", end=" ")
        else:
            print("[闲聊]", end=" ")


def main():
    """主循环：命令行个人助理"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    
    print("=" * 60)
    print("CodePal - 命令行个人助理")
    print("=" * 60)
    print("命令: /summarize  /save  /clear  /exit")
    print("开始对话吧！")
    print("-" * 60)
    
    while True:
        try:
            user_input = input("\n你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break
        
        if not user_input:
            continue
        
        # ---- 处理内置命令 ----
        if user_input.startswith("/"):
            cmd = user_input.lower()
            if cmd == "/exit":
                print("再见！")
                break
            elif cmd == "/clear":
                messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                print("对话已清空。")
            elif cmd == "/save":
                save_conversation(messages)
            elif cmd == "/summarize":
                print("\n生成摘要...")
                summary = summarize_history(messages)
                print(f"\n对话摘要:\n{summary}")
            else:
                print(f"未知命令: {user_input}")
            continue
        
        # ---- 正常对话流程 ----
        # 1. 意图识别
        intent = classify_intent(user_input)
        print_label(intent.get("intent", "chat"))
        
        # 2. 对话
        reply = chat(messages, user_input)
        print(f"\nCodePal: {reply}")
        
        # 3. 窗口裁剪（防止 messages 过长）
        messages = trim_messages(messages, max_rounds=10)

    # 退出前自动保存
    save_conversation(messages)


if __name__ == "__main__":
    main()

# ---- 动手实验（Modify & Break）----
# 1. 改 max_rounds=3 → 观察短期记忆丢失时的行为
# 2. 在 chat() 函数里手动 raise Exception → 观察错误处理
# 3. 把 classify_intent 的 try/except 删掉 → 观察 API 不可用时程序如何崩溃
# 4. 给 /save 命令增加 /save <filename> 参数支持
