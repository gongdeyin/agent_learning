"""
=============================================================================
文件: reflective_agent.py
目标: 带 Reflection 的 Agent — executor 完成后自我审视并修正
学习方式: 理解 Self-Reflection 模式 —— "做完再检查一遍"
=============================================================================

图拓扑:
    START → executor ⇄ tools → reflector → (通过?) → END
                                  ↓ (不通过)
                            executor (重新执行)

类比提示:
- Java: Reflection ≈ Code Review 流程 — 写完代码 → reviewer 审查 → 通过/打回修改
        ≈ @PostAuthorize in Spring Security — 执行后再检查
- JS:   ≈ lint-staged — commit 前自动检查代码质量
        ≈ test → fail → fix → test loop (TDD 循环)
- 核心: Reflection 让 Agent 成为自己的"审查者"
        检查: 回答是否完整？是否有逻辑错误？是否遗漏重要信息？
"""

import os
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

# ============================================================
# Python 语法提示:
# 反射循环: executor → reflector → executor → reflector → ... → END
# 这对应 Java: while (!reviewPassed) { execute(); review(); }
# ============================================================

# -----------------------------------------------------------
# 1. 工具
# -----------------------------------------------------------

@tool
def calculate(expression: str) -> str:
    """执行数学计算。"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except:
        return f"计算 '{expression}' 出错"


@tool
def get_weather(location: str) -> str:
    """查询天气。"""
    db = {"北京": "28°C", "上海": "31°C", "深圳": "26°C"}
    return db.get(location, f"{location}: 无数据")


tools = [calculate, get_weather]

# -----------------------------------------------------------
# 2. LLM
# -----------------------------------------------------------

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)
llm_with_tools = llm.bind_tools(tools)

# -----------------------------------------------------------
# 3. 反射提示词
# -----------------------------------------------------------

REFLECTION_PROMPT = """你是一个严格的审查者。请审查以下 Agent 的回答。

审查维度:
1. **完整性**: 是否回答了用户的所有问题？
2. **准确性**: 数据是否正确？逻辑是否严谨？
3. **相关性**: 是否有冗余或无关内容？
4. **格式**: 是否清晰易读？

如果发现任何问题，请用以下格式指出:
IMPROVEMENT_NEEDED: <具体问题描述和改进建议>

如果回答完美，请输出:
APPROVED: <简要评价>

用户问题: {question}
Agent 回答: {answer}

审查结果:"""

# -----------------------------------------------------------
# 4. 图节点
# -----------------------------------------------------------

def executor_node(state: dict) -> dict:
    """Executor: 处理用户问题 (可能会调用工具)。"""
    messages = state.get("messages", [])
    question = state.get("question", "")
    
    system_msg = SystemMessage(content="你是一个有用的助手。仔细回答问题，不要遗漏任何细节。")
    
    # 如果有反思反馈，把它加进去
    reflection_feedback = state.get("reflection_feedback", "")
    if reflection_feedback:
        system_msg = SystemMessage(
            content=f"你是一个有用的助手。上一次的回答有以下问题需要改进:\n{reflection_feedback}\n\n请重新回答，修正这些问题。"
        )
    
    full_messages = [system_msg] + list(messages)
    response = llm_with_tools.invoke(full_messages)
    
    return {"messages": [response]}


def should_call_tools(state: dict) -> Literal["tools", "reflector"]:
    """是否有工具调用？"""
    messages = state.get("messages", [])
    if not messages:
        return "reflector"
    last = messages[-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "reflector"


def reflector_node(state: dict) -> dict:
    """Reflector: 审查 Executor 的输出。
    
    Java 类比: CodeReviewer.review(PR) → APPROVED or CHANGES_REQUESTED
    """
    messages = state.get("messages", [])
    question = state.get("question", "")
    
    # 获取最新回答
    answer = ""
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            answer = msg.content
            break
    
    # 调用 LLM 进行反思
    reflection_input = REFLECTION_PROMPT.format(
        question=question,
        answer=answer,
    )
    
    reflection_response = llm.invoke([HumanMessage(content=reflection_input)])
    reflection_text = reflection_response.content
    
    print(f"\n[Reflector] 反思结果:\n{reflection_text[:300]}...")
    
    # 解析反思结果
    if "IMPROVEMENT_NEEDED" in reflection_text:
        # 提取改进建议
        feedback = reflection_text.split("IMPROVEMENT_NEEDED:", 1)[-1].strip()
        
        # 检查是否达到最大反思次数
        reflection_count = state.get("reflection_count", 0) + 1
        max_reflections = state.get("max_reflections", 2)
        
        if reflection_count >= max_reflections:
            print(f"[Reflector] 达到最大反思次数 ({max_reflections})，强制通过")
            return {
                "approved": True,
                "reflection_count": reflection_count,
                "reflection_feedback": "",
            }
        
        return {
            "approved": False,
            "reflection_feedback": feedback,
            "reflection_count": reflection_count,
        }
    else:
        return {
            "approved": True,
            "reflection_feedback": "",
            "reflection_count": state.get("reflection_count", 0),
        }


def should_reflect(state: dict) -> Literal["executor", "end"]:
    """需要重新执行吗？"""
    if state.get("approved", False):
        return "end"
    return "executor"


# -----------------------------------------------------------
# 5. 构建图
# -----------------------------------------------------------

def build_reflective_graph():
    """构建带反思的 Agent 图。
    
        START → executor ⇄ tools
                  │  ↑
                  ▼  │ (不通过)
               reflector
                  │
                  ▼ (通过)
                 END
    """
    workflow = StateGraph(dict)
    
    workflow.add_node("executor", executor_node)
    workflow.add_node("tools", ToolNode(tools))
    workflow.add_node("reflector", reflector_node)
    
    workflow.set_entry_point("executor")
    
    workflow.add_conditional_edges(
        "executor",
        should_call_tools,
        {"tools": "tools", "reflector": "reflector"},
    )
    
    workflow.add_edge("tools", "executor")
    
    workflow.add_conditional_edges(
        "reflector",
        should_reflect,
        {"executor": "executor", "end": END},
    )
    
    return workflow.compile()


# -----------------------------------------------------------
# 6. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_reflective_graph()
    
    test_cases = [
        "北京的天气是多少度？上海呢？两地的温差是多少？",
        "计算 (3.14 * 10 + 5) / 2 的结果",
    ]
    
    for question in test_cases:
        print("\n" + "=" * 70)
        print(f"问题: {question}")
        print("=" * 70)
        
        result = graph.invoke({
            "messages": [HumanMessage(content=question)],
            "question": question,
            "reflection_count": 0,
            "max_reflections": 2,
        })
        
        final_answer = ""
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage) and msg.content:
                final_answer = msg.content
                break
        
        reflections = result.get("reflection_count", 0)
        print(f"\n最终回答 (经过 {reflections} 次反思):")
        print(final_answer[:500])

"""
============================================================
动手实验建议:
1. 修改 REFLECTION_PROMPT，加入更严格的审查维度 (如安全性、偏见检查)
2. 实现渐进式反思: 第一轮检查完整性，第二轮检查准确性
3. 添加"部分通过": 某些维度通过但某些需要改进
4. 对比: 有反思 vs 无反思的 Agent，回答质量差多少？用 eval 评估
5. 保存每次反思的记录，用于后续分析 Agent 的常见错误模式
============================================================
"""
