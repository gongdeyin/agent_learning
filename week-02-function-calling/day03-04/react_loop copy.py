"""
第2周 Day 3-4：完整 ReAct 循环 ⭐ 这周最重要的文件（Hand-type Core）
====================================================================
ReAct = Reasoning（推理）+ Acting（行动）

循环流程：
  用户输入 → 模型思考 → 决定调工具？
    → Yes → 你执行函数 → 结果回传 → 模型再思考 → ...
    → No  → 直接输出回复 → 结束

Java 类比：
  这是一个 while 循环驱动的状态机。
  每次迭代 = 模型决策一次 → 你执行决策 → 把结果反馈回去。

为什么这是最重要的文件：
  所有 Agent 框架（LangGraph、AutoGen、CrewAI）的核心都是 ReAct 循环。
  看懂这个 50 行的函数，你就理解了 Agent 的本质。

学习方式：关掉文件，凭记忆手敲一遍。

Run: python week-02-function-calling/day03-04/react_loop.py
"""
from email import message
import os, json
from openai import OpenAI
from dotenv import load_dotenv

# 导入工具定义（复用上午的文件）
import sys

from openai.types.responses import response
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

def excute_tool(name:str,args:dict) ->str:
    """
    执行指定的工具函数。
    把错误作为 tool 消息返回给模型——让模型看到错误并自我纠错。
    """
    if name not in TOOL_MAP:
        return f"错误：未知工具 '{name}'"
    try:
        func = TOOL_MAP[name]
        return func(**args) 
    except Exception as e:
        return f"工具执行错误: {str(e)}"


def react_loop(user_input,max_iterations=10)->str:
    print(f"用户输入：{user_input}")
    message = [{"role":"user","content":user_input}]
    for _ in range(max_iterations):
        response = client.chat.completions.create(
            model=model,
            messages=message,
            tools=TOOLS,
            stream=False,
            max_tokens=1024,
            temperature=0.1
        )

        msg=response.choices[0].message
        if not hasattr(msg,"tool_calls") or not msg.tool_calls:
            return f"最终回答：\n{msg.content}"
        
        message.append(msg)

        for tool in msg.tool_calls:
            func_name = tool.function.name
            args = json.loads(tool.function.arguments)
            retsult = excute_tool(func_name,args)
            message.append({
                "role":"tool",
                "tool_call_id":tool.id,
                "content":retsult
            })
            print(f"工具调用：{func_name} {args} -> {retsult}")

    return "已达到最大询问次数，退出循环"

if __name__== "__main__":
    # 测试 1：单步任务
    print("=" * 60)
    print("测试 1: 查北京天气")
    print(react_loop("北京天气怎么样？"))
    
    # 测试 2：需要结合两个工具的多步任务
    print(f"\n{'=' * 60}")
    print("测试 2: 先查北京天气，再算体感温度")
    print(react_loop("北京现在多少度？如果体感温度比实际温度高 5 度，体感温度是多少？"))
    
    # 测试 3：不需要工具的纯文本回答
    print(f"\n{'=' * 60}")
    print("测试 3: Python 和 Java 的区别")
    print(react_loop("用一句话说明 Python 和 Java 的核心区别"))


