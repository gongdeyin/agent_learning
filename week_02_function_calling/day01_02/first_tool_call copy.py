"""
第2周 Day 1-2：第一次工具调用
==============================
目标：调用 API 时传入 tools 参数，观察模型如何决定是否调用工具

Run: python week_02_function_calling/day01_02/first_tool_call.py
"""
from openai.types.chat.chat_completion_message import ChatCompletionMessage
import os, json
from openai import OpenAI
from dotenv import load_dotenv
from week_02_function_calling.day01_02.tool_schema import TOOLS, TOOL_MAP

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("DEEPSEEK_BASE_URL")
model = os.getenv("DEEPSEEK_MODEL")
client: OpenAI = OpenAI(api_key=api_key, base_url=base_url)

def ask_with_tool(user_input: str):
    messages = [{"role": "user", "content": user_input}]
    
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto"  # 默认值：模型自己决定要不要调工具
    )

    msg= response.choices[0].message

    if hasattr(msg,"tool_calls") and msg.tool_calls:
        print("模型请求调用工具！")
        for tc in msg.tool_calls:
            func_name=tc.function.name
            func_args=json.loads(tc.function.arguments)
            print(f"  → 工具: {func_name}")
            print(f"  → 参数: {json.dumps(func_args, ensure_ascii=False)}")

            func=TOOL_MAP.get(func_name)
            if func:
                result=func(**func_args)
                print(f"  → 结果: {result}")
    else:
        print("模型直接回复（无需工具）：")
        print(f"  {msg.content}")

if __name__ == "__main__":
    print("=" * 60)
    print("测试 1: 成都天气怎么样？")
    ask_with_tool("北京天气怎么样？")

    print(f"\n{'=' * 60}")
    print("测试 2: 计算 (15 + 7) * 3 / 2")
    ask_with_tool("计算 (15 + 7) * 3 / 2")

    print(f"\n{'=' * 60}")
    print("测试 3 你好！今天过得怎么样？")
    ask_with_tool("你好！今天过得怎么样？")





