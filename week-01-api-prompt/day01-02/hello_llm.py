"""
第1周 Day 1-2：第一个 LLM API 请求
===================================
目标：跑通 OpenAI API，理解 system/user/assistant 三个角色的区别

Run:
    普通模式：python week-01-api-prompt/day01-02/hello_llm.py
    深度思考：.env 中设 DEEPSEEK_REASONING=true 再运行

前置：
    1. 在 .env 中配置 DEEPSEEK_API_KEY、DEEPSEEK_BASE_URL、DEEPSEEK_MODEL
    2. DEEPSEEK_REASONING=true 启用 deepseek-reasoner 推理链模式
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()  # 加载 .env 文件中的环境变量

# ---- Python 语法提示 ----
# os.getenv("KEY") 从 .env 读取配置，代码不硬编码敏感信息
# 等价于 Java Spring 的 @Value("${deepseek.api-key}")
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
)

# ---- Python 语法提示 ----
# messages 是一个 list[dict]——等价于 Java 的 List<Map<String, String>>
# f-string（f"..."）= JS 的模板字符串 `...${}...`
# ---- 核心概念 ----
# system: 设定 AI 的角色和行为边界（不会被用户看到）
# user:   用户的实际输入
# assistant: AI 的回复 / 你手动追加的历史上下文

# ---- 核心概念：messages 就是"记忆" ----
# API 不保存历史！每次你把整个对话 history 都发过去
# 第 1 轮：messages = [system, user_1]
# 第 2 轮：messages = [system, user_1, assistant_1, user_2]  ← 手动追加历史
# 第 3 轮：messages = [system, ..., assistant_2, user_3]
# ---- Java 类比 ----
# 就像每次请求都要传完整的 List<Message>，服务端不做任何 session 管理

messages: list[dict] = [
    {
        "role": "system",
        "content": (
            "你是一个 软件架构师。"
            "保持回答简洁，不超过 200 字。"
        )
    }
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

    # 2. 把用户输入追加到 messages（这就是"记忆"的存储）
    messages.append({"role": "user", "content": user_input})

    # 3. 判断是否开启深度思考模式
    reasoning_mode = os.getenv("DEEPSEEK_REASONING", "false").lower() == "true"
    model = "deepseek-reasoner" if reasoning_mode else os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # ---- 核心概念：stream=True 逐字输出 ----
    # 默认方式 = 等全部生成完再返回（像等整封邮件写完才发送）
    # stream=True   = 生成一个字就发送一个字（像打字机边打边显示）
    # ---- Java 类比 ----
    # 默认 ≈ RestTemplate 同步请求，拿到完整 ResponseEntity
    # stream ≈ WebClient + Flux<String>，逐条消费 Server-Sent Events
    kwargs = {
        "model": model,
        "messages": messages,
        "stream": True,                          # 关键！开启流式输出
        "max_tokens": 2000 if reasoning_mode else 300,
    }
    if not reasoning_mode:
        kwargs["temperature"] = 0.7  # reasoner 不支持 temperature

    stream = client.chat.completions.create(**kwargs)

    # 4. 逐块接收并实时打印（思考过程 → 最终回答）
    reasoning_buffer = ""  # 积累思考过程
    answer_buffer = ""     # 积累最终回答
    in_thinking = reasoning_mode  # 是否还在思考阶段

    for chunk in stream:
        delta = chunk.choices[0].delta if chunk.choices else None
        if not delta:
            continue

        # ---- 深度思考：先流式输出 reasoning_content ----
        if reasoning_mode and hasattr(delta, "reasoning_content") and delta.reasoning_content:
            if in_thinking:
                # 首次进入思考阶段，打印表头
                if not reasoning_buffer:
                    print(f"\n🧠 思考过程:")
                    print("-" * 40)
                print(delta.reasoning_content, end="", flush=True)  # flush=True 立即显示
                reasoning_buffer += delta.reasoning_content

        # ---- 思考结束，开始最终回答 ----
        if reasoning_mode and hasattr(delta, "content") and delta.content:
            if in_thinking and reasoning_buffer:
                print("\n" + "-" * 40)  # 思考结束分界线
                print("🤖 最终回答:")
                in_thinking = False
            elif not in_thinking and not answer_buffer:
                print("\n🤖: ", end="")
            print(delta.content, end="", flush=True)
            answer_buffer += delta.content

        # ---- 普通模式：直接流式输出 ----
        if not reasoning_mode and hasattr(delta, "content") and delta.content:
            if not answer_buffer:
                print("\n🤖: ", end="")
            print(delta.content, end="", flush=True)
            answer_buffer += delta.content

    # 5. 把 AI 回复追加到 messages（用积累的文本，思考过程不入 messages）
    messages.append({"role": "assistant", "content": answer_buffer})
    print()  # 换行
