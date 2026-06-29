"""
第1周 Day 3-4：多轮对话管理
=============================
目标：理解上下文窗口——messages 列表如何增长、何时需要裁剪

核心概念：
  LLM 是无状态的——它不"记住"之前的对话。
  所谓的"多轮对话"，本质是每次请求都把完整的历史 messages 发过去。
  这等价于你每次调用一个 REST API 时都带上全部历史记录。

Java 类比：
  每次 API 调用就像把整个聊天记录的 JSON 数组 POST 给服务端。
  服务端没有 session，全靠你每次把历史带过去。

Run: python week-01-api-prompt/day03-04/multi_turn_chat.py
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

# 系统提示词：定义 AI 的行为
system_msg = {"role": "system", "content": "你是一个友好的 Python 学习助手，回答简洁不超过 100 字。"}

# ---- Python 语法提示 ----
# messages 是 list，用 .append() 追加元素（等价于 Java list.add()）
messages = [system_msg]

def chat(user_input: str) -> str:
    """发送消息并获取回复，同时维护对话历史"""
    # 追加用户消息
    messages.append({"role": "user", "content": user_input})
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.7,
        max_tokens=200
    )
    
    reply = response.choices[0].message.content
    
    # 追加 AI 回复（关键！这样下一轮 AI 才知道自己说过什么）
    messages.append({"role": "assistant", "content": reply})
    
    return reply


# 模拟多轮对话
# 注意：AI 能"记住"之前的对话，完全是因为 messages 列表里包含了历史
print("多轮对话演示（注意 AI 如何引用前文）")
print("=" * 60)

# 第 1 轮
print(f"\n👤 用户: 什么是 list comprehension？")
print(f"🤖 AI: {chat('什么是 list comprehension？')}")

# 第 2 轮——AI 的回复引用了上一轮的"list comprehension"
print(f"\n👤 用户: 给我一个例子")
print(f"🤖 AI: {chat('给我一个例子')}")

# 第 3 轮——AI 知道我们在讨论 Python 的 list comprehension
print(f"\n👤 用户: 它和 Java Stream 有什么不同？")
print(f"🤖 AI: {chat('它和 Java Stream 有什么不同？')}")

# ---- 当前 messages 列表的状态 ----
print(f"\n{'=' * 60}")
print(f"消息列表共 {len(messages)} 条:")
for i, msg in enumerate(messages):
    role = msg["role"]
    preview = msg["content"][:60].replace("\n", " ")
    print(f"  [{i}] {role:10s}: {preview}...")

# ---- 动手实验 ----
# 1. 注释掉 messages.append(assistant 回复) 那行代码
#    重新运行，观察 AI 在第 2、3 轮是否"失忆"
# 2. 手动清空 messages（但保留 system）→ 模拟"新对话"
# 3. 思考：messages 越来越长会有什么问题？
#    （提示：Token 有上限，费用更高，回答质量可能下降）
