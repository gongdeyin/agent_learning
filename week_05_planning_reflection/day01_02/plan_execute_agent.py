"""
=============================================================================
文件: plan_execute_agent.py
目标: Plan-and-Execute Agent — planner → executor（内含工具循环）→ reporter
学习方式: 对比 ReAct Agent，理解"先计划后执行"的范式差异
=============================================================================

图拓扑:
    START → planner → executor ⇄ tools (工具循环) → reporter → END

类比提示:
- Java: Planner ≈ ProjectManager, Executor ≈ Developer, Reporter ≈ Technical Writer
        三者串联工作: PM 制定计划 → Dev 逐个执行 → Writer 撰写报告
- JS:   ≈ CI/CD Pipeline: plan job → execute jobs (parallel/sequential) → report job
- 与 ReAct 的区别: ReAct 每个 step 都要重新思考下一步，P&E 一次规划后逐步执行
"""

import os
import json
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from week_05_planning_reflection.day01_02.planner_node import PlannerNode, Plan, PlanStep

# ============================================================
# Python 语法提示:
# 状态中添加自定义字段: state["plan"] = Plan 对象，state["current_step"] = int
# 这对应 Java: class AgentState { Plan plan; int currentStep; ... }
# ============================================================

# -----------------------------------------------------------
# 1. 工具定义
# -----------------------------------------------------------

@tool
def get_weather(location: str) -> str:
    """查询城市天气。"""
    db = {"北京": "28°C 晴", "上海": "31°C 多云", "深圳": "26°C 雨"}
    return db.get(location, f"{location}: 未找到数据")


@tool
def calculate(expression: str) -> str:
    """执行数学计算。"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算错误: {e}"


@tool
def web_search(query: str) -> str:
    """搜索网络信息 (Mock)。"""
    mock_db = {
        "AI Agent": "AI Agent 是能自主执行任务的智能体，2026年主要趋势包括多Agent协作、工具调用标准化。",
        "天气": "中国气象局发布的最新预报。",
    }
    for k, v in mock_db.items():
        if k in query:
            return v
    return f"关于 '{query}' 的搜索结果: 暂无详细信息。"


tools = [get_weather, calculate, web_search]
tool_names = [t.name for t in tools]

# -----------------------------------------------------------
# 2. LLM 配置
# -----------------------------------------------------------

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)
llm_with_tools = llm.bind_tools(tools)

# -----------------------------------------------------------
# 3. Planner 实例
# -----------------------------------------------------------

planner = PlannerNode(llm=llm, available_tools=tool_names)

# -----------------------------------------------------------
# 4. 图节点
# -----------------------------------------------------------

def planner_node_fn(state: dict) -> dict:
    """Planner 节点: 分析目标，输出执行计划。"""
    goal = state["messages"][-1].content
    plan = planner.plan(goal)
    
    print(f"\n[Planner] 计划已生成: {len(plan.steps)} 个步骤")
    print(planner.format_plan_for_display(plan))
    
    return {
        "plan": plan.dict(),
        "current_step": 0,
        "execution_results": [],
        "plan_completed": False,
    }


def executor_node_fn(state: dict) -> dict:
    """Executor 节点: 执行当前步骤，如果需要工具则触发 tool calling。
    
    如果当前步骤不需要工具 (tool="none")，直接用 LLM 处理。
    如果需要工具，LLM 会发起 tool_calls。
    """
    plan_dict = state.get("plan", {})
    current_step_idx = state.get("current_step", 0)
    steps = plan_dict.get("steps", [])
    
    if current_step_idx >= len(steps):
        return {"plan_completed": True}
    
    current_step = steps[current_step_idx]
    
    # 构建执行提示词
    step_info = json.dumps(current_step, ensure_ascii=False)
    exec_prompt = f"""执行以下计划步骤:

当前进度: 第 {current_step_idx + 1}/{len(steps)} 步
步骤详情: {step_info}

已完成步骤的结果:
{json.dumps(state.get('execution_results', []), ensure_ascii=False, indent=2)}

请执行当前步骤。如果需要使用工具，直接调用它们。执行完成后请输出步骤结果。"""
    
    messages = [HumanMessage(content=exec_prompt)]
    response = llm_with_tools.invoke(messages)
    
    return {"messages": [response]}


def should_call_tools(state: dict) -> Literal["tools", "next_step"]:
    """判断 executor 是否需要调用工具。"""
    messages = state.get("messages", [])
    if not messages:
        return "next_step"
    
    last_msg = messages[-1]
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "tools"
    return "next_step"


def advance_step(state: dict) -> dict:
    """推进到下一步，保存当前步骤结果。"""
    messages = state.get("messages", [])
    current_step_idx = state.get("current_step", 0)
    results = state.get("execution_results", [])
    
    # 收集本轮执行结果
    if messages:
        result_text = messages[-1].content if hasattr(messages[-1], "content") else ""
        results.append({
            "step": current_step_idx + 1,
            "result": str(result_text)[:500],
        })
    
    next_step = current_step_idx + 1
    plan_steps = state.get("plan", {}).get("steps", [])
    
    return {
        "current_step": next_step,
        "execution_results": results,
        "plan_completed": next_step >= len(plan_steps),
        "messages": [],  # 清空本轮消息
    }


def should_continue_execution(state: dict) -> Literal["executor", "reporter"]:
    """是否还有步骤需要执行？"""
    if state.get("plan_completed", False):
        return "reporter"
    return "executor"


def reporter_node_fn(state: dict) -> dict:
    """Reporter 节点: 汇总所有步骤结果，生成最终报告。"""
    goal = state.get("plan", {}).get("goal", "未知目标")
    results = state.get("execution_results", [])
    
    report_prompt = f"""请根据以下执行结果生成最终报告:

目标: {goal}

执行结果:
{json.dumps(results, ensure_ascii=False, indent=2)}

请撰写一份简洁的最终报告，包括:
1. 目标回顾
2. 执行过程概述
3. 关键发现/结果
4. 结论"""
    
    response = llm.invoke([
        SystemMessage(content="你是一个专业的技术报告撰写者。"),
        HumanMessage(content=report_prompt),
    ])
    
    return {
        "messages": [response],
        "final_report": response.content,
    }


# -----------------------------------------------------------
# 5. 构建图
# -----------------------------------------------------------

def build_plan_execute_graph():
    """构建 Plan-and-Execute Agent 图。
    
    图结构:
        START → planner → executor ⇄ tools
                     ↑        │
                     │   (下一步)  
                     │        ↓
                     └── next_step → reporter → END
    """
    workflow = StateGraph(dict)
    
    workflow.add_node("planner", planner_node_fn)
    workflow.add_node("executor", executor_node_fn)
    workflow.add_node("tools", ToolNode(tools))
    workflow.add_node("next_step", advance_step)
    workflow.add_node("reporter", reporter_node_fn)
    
    workflow.set_entry_point("planner")
    
    # planner → executor
    workflow.add_edge("planner", "executor")
    
    # executor 条件边: 需要工具？
    workflow.add_conditional_edges(
        "executor",
        should_call_tools,
        {"tools": "tools", "next_step": "next_step"},
    )
    
    # tools → executor (工具循环)
    workflow.add_edge("tools", "executor")
    
    # next_step 条件边: 还有步骤吗？
    workflow.add_conditional_edges(
        "next_step",
        should_continue_execution,
        {"executor": "executor", "reporter": "reporter"},
    )
    
    # reporter → END
    workflow.add_edge("reporter", END)
    
    return workflow.compile()


# -----------------------------------------------------------
# 6. 运行测试
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_plan_execute_graph()
    
    queries = [
        "查询北京和上海的天气，计算两地温差",
        "研究 AI Agent 的发展趋势并给出学习建议",
    ]
    
    for query in queries:
        print("\n" + "=" * 70)
        print(f"用户目标: {query}")
        print("=" * 70)
        
        result = graph.invoke({
            "messages": [HumanMessage(content=query)],
        })
        
        if "final_report" in result:
            print(f"\n{'='*70}")
            print("最终报告:")
            print(f"{'='*70}")
            print(result["final_report"][:1000])

"""
============================================================
动手实验建议:
1. 添加 plan revision: 某步骤失败时，回到 planner 重新规划剩余步骤
2. 实现并行执行: 无依赖关系的步骤可以同时执行
3. 添加步骤验证: 每步执行完检查结果是否匹配预期
4. 对比: 同样的问题用 ReAct Agent 和 P&E Agent，哪个效率更高？结果更完整？
5. 在 advance_step 中添加错误处理: 如果步骤失败，标记失败并继续
============================================================
"""
