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
import os, json
from openai import OpenAI
from dotenv import load_dotenv

# 导入工具定义（复用上午的文件）
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../day01-02'))
from tool_schema import TOOLS, TOOL_MAP

load_dotenv()
client = OpenAI()


def execute_tool(name: str, args: dict) -> str:
    """
    执行指定的工具函数。
    把错误作为 tool 消息返回给模型——让模型看到错误并自我纠错。
    """
    func = TOOL_MAP.get(name)
    if not func:
        return f"错误：未知工具 '{name}'"
    try:
        return func(**args)  # **args = dict 解包为关键字参数
    except Exception as e:
        return f"工具执行错误: {str(e)}"


def react_loop(user_input: str, max_iterations: int = 10) -> str:
    """
    ReAct 循环主函数——Agent 的"心跳"。
    
    这是整个 8 周课程最重要的一个函数。理解它，后面的框架都是它的变体。
    
    参数:
        user_input: 用户的原始输入
        max_iterations: 最大循环次数（防止无限循环）
    返回:
        AI 的最终回复文本
    """
    # 初始化消息列表——只有用户的原始输入
    messages = [{"role": "user", "content": user_input}]
    
    # ---- Python 语法提示 ----
    # for i in range(n) = Java: for (int i = 0; i < n; i++)
    # enumerate = 自带计数器
    for i in range(max_iterations):
        print(f"\n[循环 {i + 1}/{max_iterations}]")
        
        # Step 1: 调用模型
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS
        )
        msg = response.choices[0].message
        print(f"  模型响应: tool_calls={hasattr(msg, 'tool_calls') and bool(msg.tool_calls)}")
        
        # Step 2: 判断——模型是否需要调用工具？
        if not hasattr(msg, "tool_calls") or not msg.tool_calls:
            # 终止条件：模型给出最终文本回复
            print(f"  → 最终回复（{i + 1} 次循环后）")
            return msg.content
        
        # Step 3: 追加 assistant 消息（含 tool_calls）
        messages.append(msg)
        
        # Step 4: 执行每个工具调用
        tool_results = []
        for tc in msg.tool_calls:
            func_name = tc.function.name
            func_args = json.loads(tc.function.arguments)
            
            print(f"  🔧 调用: {func_name}({json.dumps(func_args, ensure_ascii=False)})")
            
            result = execute_tool(func_name, func_args)
            print(f"  📤 结果: {result}")
            
            # Step 5: 构造 tool 角色消息并追加
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result
            })
        
        # 循环继续——模型会看到工具执行结果，基于此做下一轮决策
    
    # 安全阀：达到最大循环次数
    return "已超过最大迭代次数，请简化你的问题。"


if __name__ == "__main__":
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
