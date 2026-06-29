"""
第2周 Day 3-4：多工具串联调用
==============================
目标：让 Agent 在一次提问中自动串联多个工具

例如：用户问"北京的体感温度是多少？"
  1. 模型先调 get_weather("北京") → 得到 "25°C"
  2. 模型再调 calculate("25 + 5") → 得到 30
  3. 模型返回："北京体感温度约 30°C"

Run: python week-02-function-calling/day03-04/multi_tool_chain.py
"""
import os, json, sys
from openai import OpenAI
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../day01-02'))
from tool_schema import TOOLS, TOOL_MAP

load_dotenv()
client = OpenAI()

def multi_step_task(user_input: str) -> str:
    """展示 Agent 如何自动串联多个工具"""
    messages = [{"role": "user", "content": user_input}]
    tool_call_log = []  # 记录所有工具调用，便于观察
    
    for i in range(10):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS
        )
        msg = response.choices[0].message
        
        if not hasattr(msg, "tool_calls") or not msg.tool_calls:
            # 打印工具调用链
            print("工具调用链:")
            for step in tool_call_log:
                print(f"  {step}")
            print(f"\n最终回答:\n{msg.content}")
            return msg.content
        
        messages.append(msg)
        
        for tc in msg.tool_calls:
            func = TOOL_MAP[tc.function.name]
            args = json.loads(tc.function.arguments)
            result = func(**args)
            tool_call_log.append(
                f"🔧 {tc.function.name}({args}) → {result}"
            )
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result
            })
    
    return "任务超时"


if __name__ == "__main__":
    print("演示：多工具串联调用")
    print("=" * 60)
    multi_step_task("北京和上海的温差是多少？")
    print()
    multi_step_task("杭州天气如何？如果降温 5 度是多少度？")
