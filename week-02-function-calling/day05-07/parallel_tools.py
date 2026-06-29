"""
第2周 Day 5-7：并行工具调用
============================
目标：用 asyncio 并行执行多个独立的工具调用

一次请求可能触发多个 tool_calls（如同时查北京和上海天气）。
这些调用互不依赖，可以并行执行。

JS 类比：asyncio.gather() = Promise.all()
Java 类比：asyncio.gather() = CompletableFuture.allOf()

Run: python week-02-function-calling/day05-07/parallel_tools.py
"""
import asyncio, os, json, sys
from openai import OpenAI
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../day01-02'))
from tool_schema import TOOLS, TOOL_MAP

load_dotenv()
client = OpenAI()

async def execute_tool_async(name: str, args: dict) -> dict:
    """异步执行单个工具（模拟 IO 操作）"""
    await asyncio.sleep(0.1)  # 模拟网络延迟
    func = TOOL_MAP.get(name)
    result = func(**args) if func else f"未知工具: {name}"
    return {"name": name, "args": args, "result": result}

async def execute_parallel(tool_calls: list) -> list[dict]:
    """并行执行所有工具调用"""
    tasks = [execute_tool_async(tc.function.name, json.loads(tc.function.arguments)) for tc in tool_calls]
    return await asyncio.gather(*tasks)  # Promise.all 等价物

async def agent_with_parallel(user_input: str) -> str:
    """支持并行工具调用的 Agent"""
    messages = [{"role": "user", "content": user_input}]
    for _ in range(10):
        response = client.chat.completions.create(model="gpt-4o-mini", messages=messages, tools=TOOLS)
        msg = response.choices[0].message
        if not hasattr(msg, "tool_calls") or not msg.tool_calls:
            return msg.content
        messages.append(msg)
        results = await execute_parallel(msg.tool_calls)
        for tc, r in zip(msg.tool_calls, results):
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": r["result"]})
    return "超时"

if __name__ == "__main__":
    print("并行工具调用演示（同时查两个城市天气）：")
    result = asyncio.run(agent_with_parallel("北京和上海天气分别怎么样？"))
    print(f"\n{result}")
