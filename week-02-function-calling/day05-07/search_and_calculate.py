"""
第2周 Day 5-7：搜索 + 计算 综合测试
=====================================
周末检验：你的 Agent 能否自主决定工具调用顺序，完成多步任务？

测试任务："搜索马斯克年龄，并计算他出生年份"
  → Agent 应该先搜索 → 得到年龄 → 再计算出生年份

Run: python week-02-function-calling/day05-07/search_and_calculate.py
"""
from openai._client import OpenAI


import os, json, sys
from openai import OpenAI
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../day01-02'))
from tool_schema import TOOLS, TOOL_MAP

load_dotenv()
base_url=os.getenv("DEEPSEEK_BASE_URL")
model=os.getenv("DEEPSEEK_MODEL")
api_key=os.getenv("DEEPSEEK_API_KEY")
client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

def agent(user_input: str) -> str:
    """通用的 ReAct Agent"""
    messages = [{"role": "user", "content": user_input}]
    for i in range(8):
        response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
        msg = response.choices[0].message
        if not hasattr(msg, "tool_calls") or not msg.tool_calls:
            return msg.content
        messages.append(msg)
        for tc in msg.tool_calls:
            func = TOOL_MAP.get(tc.function.name)
            args = json.loads(tc.function.arguments)
            result = func(**args) if func else "未知工具"
            print(f"  🔧 {tc.function.name}({args}) → {result}")
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
    return "超时"

if __name__ == "__main__":
    print("=" * 60)
    print("周末检验：多步推理任务")
    print("=" * 60)
    result = agent("计算马斯克出生于哪一年，需要进行计算")
    print(f"\n最终回答: {result}")
