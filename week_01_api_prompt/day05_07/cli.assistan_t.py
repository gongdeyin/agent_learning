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
from typing import Optional
from openai import OpenAI
from dotenv import load_dotenv
from datetime import datetime


load_dotenv()
model_name = os.getenv("DEEPSEEK_MODEL")
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"), 
base_url=os.getenv("DEEPSEEK_BASE_URL"))

SYSTEM_PROMPT = """你是 CodePal，一个面向资深开发者的编程助理。
用户有 Java/OC/Swift/JS 多年经验，正在学习 Python 和 AI Agent 开发。

# 风格
- 直接、技术化，用 Java/JS 类比解释 Python 概念
- 代码示例用 Type Hints
- 简洁，不超过 150 字"""

INTENT_PROMPT = """分析用户输入，返回 JSON:
{"intent": "query"|"command"|"chat", "entities": [...]}
只输出 JSON。"""

SUMMARY_PROMPT = "请将以下对话历史总结为简洁的要点，不超过200字。"

def classify_intent(user_input: str) ->dict:
    try:
        response = client.chat.completions.create(
            model=model_name,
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

def chat(message:list,user_input:str) ->str:
    message.append({"role":"user","content":user_input})
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=message,
            temperature=0.5,
            max_tokens=400)
        reply = response.choices[0].message.content
    except Exception as e:
        reply = f"[错误] API 调用失败: {e}"

    message.append({"role":"assistant","content":reply})    
    return reply


def trim_messages(message:list,max_rounds:int=10) ->list:
    system_message = [m for m in message if m["role"] == "system"]
    other_messages = [m for m in message if m["role"] != "system"]
    recent = other_messages[-(max_rounds * 2):]
    return system_message + recent

def summarize_history(messages: list) -> Optional[str]:
    dialog_text = "\n".join(f"[{m['role']}]:{m['content'][:200]}"
    for m in messages if m["role"] != "system"
    )

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SUMMARY_PROMPT},
                {"role": "user", "content": dialog_text}
            ],
            temperature=0.5,
            max_tokens=400
        )
        summary = response.choices[0].message.content
    except Exception as e:
        summary = f"[错误] API 调用失败: {e}"
    return summary

def save_conversation(message:list)->None:
    file_name = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(file=file_name,mode="w",encoding="utf-8") as f:
        json.dump(message,fp=f,ensure_ascii=False,indent=2)

    print(f"对话已保存到 {file_name}")

def print_label(intent:str)->None:
    if intent == "query":
        print("[查询]", end=" ")
    elif intent == "command":
        print("[指令]", end=" ")
    else:
        print("[闲聊]", end=" ")

def main():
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

        if user_input.startswith("/"):
            cmd = user_input.lower()
            if cmd == "/exit":
                print("再见！")
                break
            elif cmd == "/clear":
                messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                print("对话已清空！")
            elif cmd == "/save":
                save_conversation(messages)
                print("对话保存！")
            elif cmd == "/summarize":
                print("\n生成摘要...")
                summary = summarize_history(messages)
                print(f"\n摘要: {summary}")
            else:
                print(f"[错误] 未知命令: {user_input}")
        else:
            intent = classify_intent(user_input)
            print_label(intent.get("intent","chat"))

            replay = chat(messages,user_input)
            print(f"\nCodePal: {replay}")

            messages = trim_messages(messages,max_rounds=10)

if __name__ == "__main__":
    main()

            





