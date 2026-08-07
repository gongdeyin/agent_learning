"""
第7周 Day 5-7：Streaming 流式 API 服务（P0 补强）
==============================================
目标：把 Agent 的流式输出通过 FastAPI 暴露成 SSE 接口，
      让前端实时渲染"打字机"效果。

技术栈：
  - FastAPI + StreamingResponse → SSE (Server-Sent Events)
  - 生成器函数 → 逐块产出数据
  - 同时演示 LangGraph 的 stream() 如何接入

类比提示：
  - Java:   StreamingResponse ≈ ResponseEntity<StreamingResponseBody>
            SSE ≈ SseEmitter（Spring 的服务器推送事件）
  - JS:     ≈ fetch + ReadableStream + TextDecoder 逐块读取
  - iOS:    ≈ URLSession dataTask 边下载边渲染

对比（week_07/day05_07/fastapi_server.py）：
  - fastapi_server.py: 一次性 JSON 响应（简单，但用户要等全部生成完）
  - streaming_server.py: SSE 流式响应（用户体验好，实现稍复杂）

Run:
  1. uvicorn week_07_engineering.day05_07.streaming_server:app --reload
  2. curl -N http://localhost:8000/chat/stream?message=你好
  3. 或用浏览器访问 http://localhost:8000/ 看模拟前端效果
"""
import json
import time
import os
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, HTMLResponse

# 真实调用 LLM 用（未配置 Key 时自动降级为模拟流）
try:
    from openai import OpenAI
    from dotenv import load_dotenv
    load_dotenv()
    _client = OpenAI() if os.getenv("OPENAI_API_KEY") else None
except Exception:
    _client = None

app = FastAPI(title="Streaming Agent API")

# 全局的"简易对话历史"（仅演示用；生产请用 week_03 的 Checkpoint）
_history: list[dict] = []


# ============================================================
# 核心：生成器函数 — 流式输出的"源头"
# ============================================================

def _mock_chunks(text: str, delay: float = 0.05):
    """
    模拟流式输出：把一段文字按字切分，每 50ms 产出一块。
    作用：没有 API Key 时也能完整演示 SSE 机制。

    类比：Java 里用一个阻塞队列 + 定时任务模拟数据流。
    """
    for i in range(0, len(text), 3):  # 每 3 个字一块
        time.sleep(delay)             # 模拟网络/生成延迟
        yield text[i:i + 3]


def _llm_chunks(user_message: str):
    """
    真实 LLM 流式输出。
    与 week_01 streaming_basics.py 实验 1 完全相同的模式：
    stream=True → for chunk → delta.content。
    """
    stream = _client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": "你是一个简洁的中文助手，每次回复不超过 50 字。"},
            {"role": "user", "content": user_message},
        ],
        stream=True,
        max_tokens=100,
    )
    for chunk in stream:
        piece = chunk.choices[0].delta.content
        if piece:
            yield piece


def _agent_chunks(user_message: str):
    """
    统一入口：有 Key 且网络可用 → 真实 LLM；否则 → 模拟流。
    这样教程在任何环境（无 Key / 无网络）都能跑起来。
    """
    if _client is not None:
        try:
            yield from _llm_chunks(user_message)
            return
        except Exception as e:
            # 网络不可达 / Key 无效时降级，保证接口永远有响应
            print(f"[降级为模拟流] API 调用失败: {type(e).__name__}")
    reply = (
        f"[模拟回复] 你问的是「{user_message[:30]}」。"
        "配置 OPENAI_API_KEY 且网络可达后这里会变成真实的流式输出。"
    )
    yield from _mock_chunks(reply)


# ============================================================
# SSE 格式化 — 把文本块包装成 Server-Sent Events 格式
# ============================================================

def _to_sse(chunk: str) -> str:
    """
    SSE 协议格式：data: <内容>\n\n
    类比：HTTP chunked 传输的每个块；前端 EventSource 自动解析。

    Java 对照：SseEmitter.send(SseEventBuilder...)
    JS 对照：  EventSource / fetch + ReadableStream
    """
    payload = json.dumps({"delta": chunk}, ensure_ascii=False)
    return f"data: {payload}\n\n"


# ============================================================
# API 1：/chat/stream — 文本流式对话（SSE）
# ============================================================

@app.get("/chat/stream")
async def chat_stream(message: str = "你好"):
    """
    流式对话接口。返回 text/event-stream。
    前端用法（JS）:
        const es = new EventSource('/chat/stream?message=你好')
        es.onmessage = (e) => render(e.data)  // 每次收到一个 delta

    curl 用法:
        curl -N "http://localhost:8000/chat/stream?message=你好"
    """

    async def event_generator() -> AsyncGenerator[str, None]:
        # 发送"开始"标记（可选）
        yield _to_sse("[开始]")
        # 逐块产出
        for chunk in _agent_chunks(message):
            yield _to_sse(chunk)
        # 发送"结束"标记
        yield _to_sse("[DONE]")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",  # ← SSE 的关键 Content-Type
        headers={
            "Cache-Control": "no-cache",          # 禁止缓存，实时推送
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",            # 禁用 Nginx 缓冲（生产要点）
        },
    )


# ============================================================
# API 2：/chat/stream-full — 流式但返回完整 JSON
# ============================================================

@app.get("/chat/stream-full")
async def chat_stream_full(message: str = "你好"):
    """
    变体：内部流式生成，但服务端拼装完整文本后一次性返回 JSON。
    适用场景：后端需要完整结果（存库/摘要），前端不需要打字机。
    """
    # 收集所有 chunk
    collected = "".join(_agent_chunks(message))
    _history.append({"role": "user", "content": message})
    _history.append({"role": "assistant", "content": collected})
    return {"reply": collected, "history_len": len(_history)}


# ============================================================
# API 3：/chat/langgraph-stream — 演示 LangGraph stream() 接入
# ============================================================

def build_langgraph_chat():
    """构建一个带真实流式能力的 LangGraph 图（复习 week_03）。"""
    from langgraph.graph import StateGraph, START, END
    from typing import TypedDict

    class AgentState(TypedDict):
        messages: list

    def agent_node(state: AgentState) -> AgentState:
        """节点内使用流式生成，把 chunk 存进 state 的 stream_buffer"""
        stream_buffer = []
        for chunk in _agent_chunks(state["messages"][-1]["content"]):
            stream_buffer.append(chunk)
        return {"messages": [{"role": "assistant", "content": "".join(stream_buffer)}]}

    builder = StateGraph(AgentState)
    builder.add_node("agent", agent_node)
    builder.add_edge(START, "agent")
    builder.add_edge("agent", END)
    return builder.compile()


@app.get("/chat/langgraph-stream")
async def langgraph_stream(message: str = "你好"):
    """
    用 LangGraph 的 stream() 逐节点产出 —— 可以拿到
    每个节点的中间状态，而不只是最终答案。

    类比：Java 里打印每个中间步骤的执行日志。
    """

    async def event_generator() -> AsyncGenerator[str, None]:
        graph = build_langgraph_chat()
        # graph.stream() 每次产出一个"节点执行结果"
        # stream_mode="updates" → 只输出节点更新的内容
        for step in graph.stream(
            {"messages": [{"role": "user", "content": message}]},
            stream_mode="updates",
        ):
            for node_name, node_update in step.items():
                yield _to_sse(f"[节点 {node_name}] {node_update}")
        yield _to_sse("[DONE]")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


# ============================================================
# 模拟前端页面 — 浏览器里看打字机效果
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def index():
    """一个极简 HTML 页面：用 EventSource 消费流式接口。"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <title>Streaming Demo</title>
      <style>
        body { font-family: -apple-system, sans-serif; max-width: 640px; margin: 40px auto; padding: 0 20px; }
        #output { background: #f6f8fa; border-radius: 8px; padding: 16px; min-height: 120px; white-space: pre-wrap; }
        input, button { padding: 8px 12px; font-size: 15px; margin: 4px; }
      </style>
    </head>
    <body>
      <h2>Agent 流式输出演示（SSE）</h2>
      <input id="msg" value="你好，介绍一下你自己" style="width:60%">
      <button onclick="start()">发送</button>
      <button onclick="stop()">停止</button>
      <div id="output">等待输入...</div>
      <script>
        let es = null;
        function start() {
          const msg = document.getElementById('msg').value;
          const out = document.getElementById('output');
          out.textContent = '';
          // EventSource 只能 GET，参数放 query string
          es = new EventSource('/chat/stream?message=' + encodeURIComponent(msg));
          es.onmessage = (e) => {
            const data = JSON.parse(e.data).delta;
            if (data === '[DONE]') { es.close(); return; }
            out.textContent += data;
          };
          es.onerror = () => { es.close(); };
        }
        function stop() { if (es) es.close(); }
      </script>
    </body>
    </html>
    """


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("streaming_server:app", host="0.0.0.0", port=8000, reload=True)

# ---- 动手实验（Modify & Break）----
# 1. 用 curl -N 看 SSE 原始报文格式（每个 data: 块）
# 2. 在 _agent_chunks 里加 time.sleep(0.2) → 感受前端渲染节奏变化
# 3. 把 /chat/langgraph-stream 改成 stream_mode="values" → 观察输出差异
# 4. 去掉 X-Accel-Buffering 头 → 生产环境 + Nginx 时会发生什么？
# 5. 结合 week_03 checkpoint_tutorial.py：给流式接口加上 thread_id 多轮记忆
