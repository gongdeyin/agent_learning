"""
第2周 Day 5-7：健壮的 Agent（错误处理 + 循环控制）
====================================================
目标：处理工具执行失败、防止无限循环、让模型自我纠错

Run: python week-02-function-calling/day05-07/robust_agent.py
"""
import os, json, sys
from openai import OpenAI
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../day01-02'))
from tool_schema import TOOLS, TOOL_MAP

load_dotenv()
client = OpenAI()

def execute_tool_safe(name: str, args: dict) -> str:
    """安全地执行工具——返回结果或错误信息，让模型自我纠错"""
    func = TOOL_MAP.get(name)
    if not func:
        return f"错误：工具 '{name}' 未注册。可用工具：{list(TOOL_MAP.keys())}"
    try:
        result = func(**args)
        if result is None or result == "":
            return f"工具 {name} 返回了空结果"
        return result
    except ZeroDivisionError:
        return "数学错误：不能除以零"
    except KeyError as e:
        return f"参数错误：缺少必要参数 {e}"
    except Exception as e:
        return f"工具 {name} 执行异常：{type(e).__name__}: {str(e)}"


def robust_agent(user_input: str, max_iterations: int = 5) -> str:
    """健壮的 Agent——完善的错误处理和循环控制"""
    messages = [{"role": "user", "content": user_input}]
    stats = {"tool_calls": 0, "errors": 0, "iterations": 0}
    
    for i in range(max_iterations):
        stats["iterations"] = i + 1
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini", messages=messages, tools=TOOLS)
        except Exception as e:
            return f"API 调用失败: {e}"
        
        msg = response.choices[0].message
        if not hasattr(msg, "tool_calls") or not msg.tool_calls:
            print(f"\n统计: {stats['iterations']}次循环, {stats['tool_calls']}次工具调用, {stats['errors']}次错误")
            return msg.content
        
        messages.append(msg)
        for tc in msg.tool_calls:
            stats["tool_calls"] += 1
            args = json.loads(tc.function.arguments)
            result = execute_tool_safe(tc.function.name, args)
            if result.startswith("错误") or result.startswith("工具"):
                stats["errors"] += 1
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
    
    return "任务超过最大执行步骤，请简化请求。"

if __name__ == "__main__":
    print("=" * 60)
    print("测试 1: 正常天气查询")
    print(robust_agent("杭州天气？"))
    print(f"\n{'=' * 60}")
    print("测试 2: 查询不存在的城市")
    print(robust_agent("火星天气怎么样？"))
    print(f"\n{'=' * 60}")
    print("测试 3: 除零错误")
    print(robust_agent("计算 100 除以 0 的结果"))
