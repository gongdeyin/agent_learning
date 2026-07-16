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
import time
from openai import OpenAI
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()

# 获取环境变量
api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("DEEPSEEK_BASE_URL")
model = os.getenv("DEEPSEEK_MODEL")

# 创建 OpenAI 客户端  
client = OpenAI(
  api_key=api_key, 
  base_url=base_url,
  )

messages = [
    {"role": "system", 
    "content": (  
    "你是一个 软件架构师。" )
    },
]

print("=" * 60)
print("🤖 多轮对话模式（输入 quit 退出）")
print("=" * 60)

while True:
    # 1. 获取用户输入
    user_input = input("\n你: ").strip()
    if user_input.lower() == "quit":
       print("对话结束。")
       break

    # 2. 追加用户输入到 messages 列表中
    messages.append({"role": "user", "content": user_input})

    start_time = time.time()  # 记录本轮开始时间

    kwargs = {
            "model": model, 
            "messages": messages, 
            "stream": True, 
            "max_tokens": 3000,
            "timeout":30,
            "stream_options": {"include_usage": True},  # 流式模式下返回 token 用量
            }

    stream = client.chat.completions.create(**kwargs)

    # 4. 逐字输出流式响应（思考过程 → 最终回答）
    reasoning_buffer = ""
    answer_buffer = ""
    in_thinking = False
    usage = None  # 用于存储最后一个 chunk 的 token 统计
    for chunk in stream:
        # 捕获最后一个 chunk 的 usage（此时 choices 为空）
        if hasattr(chunk, "usage") and chunk.usage:
            usage = chunk.usage

        delta = chunk.choices[0].delta if chunk.choices else None
        if not delta:
            continue

        if hasattr(delta, "reasoning_content") and delta.reasoning_content:
            if not in_thinking:
                print(f"\n🧠 思考过程:")
                in_thinking = True
            print(delta.reasoning_content, end="", flush=True)
            reasoning_buffer += delta.reasoning_content

        # ---- 最终回答 ----
        if hasattr(delta, "content") and delta.content:
            if in_thinking:
                # 思考→回答的过渡：只打印一次分隔线
                print("\n" + "-" * 40, flush=True)
                print("🤖 最终回答:", flush=True)
                in_thinking = False
            
            print(delta.content, end="", flush=True)
            answer_buffer += delta.content

    # 5. 流结束，把完整回答追加到 messages（关键：在 for 循环外面）
    messages.append({"role": "assistant", "content": answer_buffer})

    # 6. 打印本轮 token 用量和耗时
    elapsed = time.time() - start_time
    if usage:
        print(f"\n📊 Token 用量: 输入 {usage.prompt_tokens} | 输出 {usage.completion_tokens} | 总计 {usage.total_tokens}")
    else:
        print("\n📊 Token 用量: 未获取到")
    print(f"⏱️ 本轮用时: {elapsed:.2f}s")



