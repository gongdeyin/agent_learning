"""
第1周 Day 3-4：Streaming 流式输出基础（P0 补强）
==============================================
目标：理解 LLM 流式输出机制 —— 为什么 ChatGPT 是"打字机"而不是等待 30 秒
      再一次性吐给你？

核心知识点：
  1. stream=True 参数 — 开启流式模式
  2. 逐 chunk 输出 — 体验"打字机"效果（首 token 延迟 TTFT 的概念）
  3. 流式累计 — 边收边拼，最终得到完整回复
  4. delta vs content — 理解 chunk 的数据结构

类比提示：
  - Java:  一次性响应 ≈ 下载整个文件后再打开；流式 ≈ FileInputStream 边读边显示
  - JS:     ≈ fetch 的 ReadableStream / SSE (Server-Sent Events)
  - iOS:    ≈ 视频边缓冲边播放，而不是等整个视频下载完

Run: python week_01_api_prompt/day03_04/streaming_basics.py
"""
import os
import sys
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI()  # 自动读 .env 的 OPENAI_API_KEY

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def _mock_stream(text: str, delay: float = 0.02):
    """模拟流式：把文本按 3 个字切块，模拟网络延迟逐块产出。

    作用：无 Key 或网络不可达时，让教程依然能演示"逐块输出"的机制。
    """
    for i in range(0, len(text), 3):
        time.sleep(delay)
        yield text[i:i + 3]


def try_stream(messages: dict, max_tokens: int = 200):
    """
    安全地发起流式请求。
    返回: (迭代器, 是否真实调用)
    真实调用失败（无 Key / 断网）时降级为模拟流，保证教程可运行。
    """
    if not os.getenv("OPENAI_API_KEY"):
        return (_mock_stream("（模拟流式）当前未配置 OPENAI_API_KEY，"
                             "以下输出为演示用的模拟文本，配置 Key 后即为真实流式输出。"), False)
    try:
        return (client.chat.completions.create(
            model=MODEL, messages=messages, max_tokens=max_tokens, stream=True,
        ), True)
    except Exception as e:
        print(f"\n[降级为模拟流] 真实调用失败: {type(e).__name__} — {str(e)[:60]}")
        return (_mock_stream("（模拟流式）网络不可达或 API 调用失败，"
                             "以下为演示文本。修复网络/Key 后即为真实流式。"), False)


# ============================================================
# 实验 1：最基础的流式调用 — 逐 chunk 打印
# ============================================================

def demo_basic_stream():
    """
    一次性调用 vs 流式调用 的对比。
    关键区别：stream=True 后，response 变成"生成器"，
    可以 for 循环逐块拿到内容 —— 类比 Java 的 Iterable/Iterator。
    """
    print("=" * 60)
    print("实验 1：基础流式调用（stream=True）")
    print("=" * 60)

    messages = [
        {"role": "system", "content": "你是简洁的助手，回复不超过 3 句话。"},
        {"role": "user", "content": "用三句话介绍什么是流式传输。"},
    ]

    # ---- 方式 A：非流式（一次性）----
    print("\n[非流式] 等待完整响应...")
    try:
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, max_tokens=200, stream=False,
        )
        full = resp.choices[0].message.content
    except Exception as e:
        print(f"  (非流式调用失败，跳过对比: {type(e).__name__})")
        full = "（演示文本）流式传输是指服务器边生成边发送数据。"

    print(f"完整回复（{len(full)} 字）: {full}")

    # ---- 方式 B：流式（逐 chunk）----
    print("\n[流式] 边生成边输出（打字机效果）:")
    stream, is_real = try_stream(messages)

    collected = []  # 边收边拼，最后合并成完整回复
    for chunk in stream:
        # ---- 数据结构解析 ----
        # 真实调用: chunk.choices[0].delta.content 是"这一小片"的增量文本
        # 模拟调用: chunk 本身就是一段文本
        if is_real:
            piece = chunk.choices[0].delta.content
        else:
            piece = chunk
        if piece:
            collected.append(piece)
            print(piece, end="", flush=True)  # flush 保证逐字打印
    print("\n")

    full_stream = "".join(collected)
    print(f"流式拼装完成，共 {len(full_stream)} 字")

    # ---- 体验 TTFT（首 Token 时间）----
    print("\n[性能视角] TTFT = Time To First Token（首字延迟）")
    print('  流式：~0.5s 就开始输出 → 用户体感"快"')
    print('  非流式：要等全部生成完（可能 10-30s）→ 用户体感"慢"')


# ============================================================
# 实验 2：流式累计 + 完整消息获取（边收边用）
# ============================================================

def demo_stream_accumulate():
    """
    流式调用但最终拿到完整文本。
    适用场景：前端要"打字机"效果，但后端仍需要完整结果
    去做后续处理（如存库、翻译、摘要）。
    """
    print("\n" + "=" * 60)
    print("实验 2：流式累计成完整消息")
    print("=" * 60)

    messages = [
        {"role": "system", "content": "你是一个 Python 导师，回复简短。"},
        {"role": "user", "content": "用一句话解释 Python 的生成器 generator。"},
    ]

    stream, is_real = try_stream(messages, max_tokens=150)
    chunks = []
    for chunk in stream:
        piece = chunk.choices[0].delta.content if is_real else chunk
        if piece:
            chunks.append(piece)

    final_text = "".join(chunks)
    print(f"收到的 chunk 数: {len(chunks)}")
    print(f"最终完整回复: {final_text}")

    # ---- 注意：流式响应里没有 choices[0].message.content！----
    print("\n[易错点] stream=True 时 response.choices[0].message.content 是 None")
    print("  必须自己拼接 delta 文本，这就是实验 1/2 做的事")


# ============================================================
# 实验 3：双流并行 — 同时处理多个流式请求
# ============================================================

def demo_parallel_stream():
    """
    进阶：多个流式请求并行（类比 Java CompletableFuture / 协程）。
    实际中常用于：一个 Agent 同时流式输出"思考过程 + 最终答案"，
    或前端同时渲染多个小组件的流式内容。
    """
    print("\n" + "=" * 60)
    print("实验 3：多个流式请求并行")
    print("=" * 60)

    for topic in ["Python", "Java", "Swift"]:
        stream, is_real = try_stream(
            [{"role": "user", "content": f"用不超过 10 个字介绍{topic}的用途。"}],
            max_tokens=50,
        )
        text = "".join(
            (c.choices[0].delta.content if is_real else c) or "" for c in stream
        )
        print(f"[{topic}] → {text}")

    print("\n[进阶提示] 真正并行流式用 AsyncOpenAI + asyncio.gather:")
    print("  from openai import AsyncOpenAI")
    print("  import asyncio")
    print("  async def run(): ... await asyncio.gather(stream_a(), stream_b())")


# ============================================================
# 主入口
# ============================================================

def main():
    demo_basic_stream()
    demo_stream_accumulate()
    demo_parallel_stream()

    print("\n" + "=" * 60)
    print("小结：Streaming 三件事")
    print("=" * 60)
    print("""
  1. 开流：create(..., stream=True)
  2. 收流：for chunk in response: chunk.choices[0].delta.content
  3. 拼接：自己把 delta 拼成完整文本（服务端没有现成的 content）

  后续课程（week_07）会用 FastAPI + StreamingResponse 把这种
  流式响应暴露成 SSE 接口，让前端实时渲染 —— 到时候你会看到
  这里的模式如何一路传递到 HTTP 层。""")


if __name__ == "__main__":
    main()

# ---- 动手实验（Modify & Break）----
# 1. 去掉 max_tokens → 观察长回复的流式效果
# 2. 把 stream=True 改成 stream=False → 对比首字延迟
# 3. 打印每个 chunk 的完整对象（print(chunk)）→ 观察 delta/finish_reason 结构
# 4. 用 AsyncOpenAI 重写实验 3，实现真正的并行流式
