"""
=============================================================================
文件: data_analyst_agent.py (周末项目)
目标: 数据分析 Agent — 自动分析 CSV/SQL 数据、生成 SQL 查询、绘图、自我修正
学习方式: 集成 Plan+Execute + Reflection + SQLTools 构建完整数据分析流水线
=============================================================================

图拓扑:
    START → planner → sql_writer → sql_executor → analyzer → reflector
                ↑                                          │ (不通过)
                └──────────────────────────────────────────┘
                (通过) → reporter → END

类比提示:
- Java: DataAnalyst ≈ Spring Boot App with: Planner → SQL Builder → JDBC Executor → Analytics Service
- JS:   ≈ Data pipeline: plan → query → analyze → review → report
- 自我修正: 如果 SQL 出错或分析不满意，自动回到 planner/sql_writer 重来
"""

import os
import json
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from week_05_planning_reflection.day05_07.sqlite_tools import run_sql_query, get_table_schema, init_sample_db

# ============================================================
# Python 语法提示:
# 自我修正循环: planner → sql → execute → analyze → reflect → (重新规划)?
# 这是一种"带反馈的规划"模式，比单纯的 Plan-and-Execute 多了反思修正
# ============================================================

# -----------------------------------------------------------
# 1. LLM
# -----------------------------------------------------------

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)

# -----------------------------------------------------------
# 2. 提示词
# -----------------------------------------------------------

PLANNER_PROMPT = """你是一个数据分析师。用户提出了数据分析需求，请先了解数据结构，然后制定分析计划。

数据库中有 sales 和 products 表。请先用 get_table_schema 了解结构。

制定一个 3-5 步的分析计划，每步对应一条 SQL 查询。
输出格式:
```
PLAN:
1. [描述] → SQL: [查询语句]
2. [描述] → SQL: [查询语句]
...
```"""

SQL_WRITER_PROMPT = """根据分析计划和数据库结构，写出可执行的 SQL 查询。
如果上一条 SQL 执行出错，修正后重新输出。

当前步骤: {step_description}
数据库: {schema}

请输出纯 SQL (不要 markdown 代码块):"""

ANALYZER_PROMPT = """你是数据分析师。请分析以下 SQL 查询结果，提取洞察:

分析问题: {question}
SQL 查询: {sql}
查询结果:
{result}

请分析:
1. 数据揭示了什么？
2. 有哪些值得关注的趋势？
3. 是否需要进一步分析？如果需要，建议下一步查什么。

输出格式: JSON
{{"insights": "...", "needs_more_analysis": true/false, "next_step": "..."}}"""

REFLECTION_PROMPT = """审查以下分析过程和结果:

用户问题: {question}
分析步骤: {steps}
分析结论: {insights}

审查标准:
1. 是否完全回答了用户问题？
2. 数据是否支持结论？
3. 是否有遗漏的维度？

如果满意，输出: APPROVED
如果需要改进，输出: REVISE: <改进建议>"""

# -----------------------------------------------------------
# 3. 图节点
# -----------------------------------------------------------

def planner_node(state: dict) -> dict:
    """分析需求，了解数据结构，制定计划。"""
    question = state["messages"][-1].content
    
    # 先了解表结构
    schema = get_table_schema.invoke({"table_name": ""})
    sales_schema = get_table_schema.invoke({"table_name": "sales"})
    
    full_prompt = PLANNER_PROMPT + f"\n\n用户需求: {question}\n\n数据库结构:\n{schema}\n{sales_schema}"
    
    response = llm.invoke([HumanMessage(content=full_prompt)])
    
    # 解析计划
    plan_text = response.content
    steps = []
    for line in plan_text.split("\n"):
        if "→ SQL:" in line or "-> SQL:" in line:
            parts = line.replace("→ SQL:", "-> SQL:").split("-> SQL:")
            if len(parts) == 2:
                desc = parts[0].strip().lstrip("0123456789. ")
                sql = parts[1].strip().strip("`")
                steps.append({"description": desc, "sql": sql})
    
    if not steps:
        # 降级: 只做一个汇总查询
        steps = [{"description": "数据汇总", "sql": "SELECT category, COUNT(*) as cnt, SUM(quantity*price) as revenue FROM sales GROUP BY category"}]
    
    print(f"[Planner] 计划: {len(steps)} 步")
    for s in steps:
        print(f"  - {s['description'][:60]}")
    
    return {
        "plan": {"steps": steps},
        "current_step": 0,
        "results": [],
        "insights": [],
        "revision_count": 0,
    }


def sql_writer_node(state: dict) -> dict:
    """根据当前步骤写/修正 SQL。"""
    plan = state.get("plan", {})
    current = state.get("current_step", 0)
    steps = plan.get("steps", [])
    
    if current >= len(steps):
        return {"all_steps_done": True}
    
    step = steps[current]
    schema_info = get_table_schema.invoke({"table_name": "sales"})
    
    prompt = SQL_WRITER_PROMPT.format(
        step_description=step["description"],
        schema=schema_info,
    )
    
    # 如果有之前的错误，追加到 prompt
    last_error = state.get("last_sql_error", "")
    if last_error:
        prompt += f"\n\n上一次查询出错: {last_error}\n请修正后输出。"
    
    response = llm.invoke([HumanMessage(content=prompt)])
    sql = response.content.strip()
    
    # 清理 markdown 格式
    sql = sql.replace("```sql", "").replace("```", "").strip()
    
    return {"current_sql": sql, "last_sql_error": ""}


def sql_executor_node(state: dict) -> dict:
    """执行 SQL 查询。"""
    sql = state.get("current_sql", "")
    result = run_sql_query.invoke({"sql": sql})
    
    if "错误" in result or "拒绝" in result:
        return {"last_sql_error": result}
    
    return {"current_result": result}


def analyzer_node(state: dict) -> dict:
    """分析 SQL 结果，提取洞察。"""
    question = state["messages"][-1].content if state.get("messages") else ""
    sql = state.get("current_sql", "")
    result = state.get("current_result", "")
    current = state.get("current_step", 0)
    
    prompt = ANALYZER_PROMPT.format(
        question=question,
        sql=sql,
        result=result,
    )
    
    response = llm.invoke([HumanMessage(content=prompt)])
    
    try:
        analysis = json.loads(response.content)
    except:
        analysis = {"insights": response.content, "needs_more_analysis": False, "next_step": ""}
    
    # 保存分析结果
    insights = state.get("insights", [])
    insights.append({
        "step": current + 1,
        "sql": sql,
        "result_summary": result[:300],
        "insight": analysis.get("insights", ""),
    })
    
    return {
        "insights": insights,
        "needs_more_analysis": analysis.get("needs_more_analysis", False),
        "next_step": current + 1,
    }


def reflector_node(state: dict) -> dict:
    """审查分析质量，决定通过还是修正。"""
    question = state["messages"][-1].content if state.get("messages") else ""
    insights = state.get("insights", [])
    revision_count = state.get("revision_count", 0)
    
    # 格式化步骤和洞察
    steps_text = json.dumps([{
        "step": i["step"],
        "sql": i["sql"],
        "insight": i["insight"][:200],
    } for i in insights], ensure_ascii=False, indent=2)
    
    prompt = REFLECTION_PROMPT.format(
        question=question,
        steps=steps_text,
        insights=json.dumps(insights, ensure_ascii=False, indent=2),
    )
    
    response = llm.invoke([HumanMessage(content=prompt)])
    review = response.content
    
    print(f"\n[Reflector] 审查结果: {review[:200]}...")
    
    if "APPROVED" in review:
        return {"approved": True}
    elif revision_count >= 2:
        print("[Reflector] 达到最大修正次数，强制通过")
        return {"approved": True}
    else:
        return {
            "approved": False,
            "revision_feedback": review.replace("REVISE:", "").strip(),
            "revision_count": revision_count + 1,
        }


def reporter_node(state: dict) -> dict:
    """生成最终分析报告。"""
    question = state["messages"][-1].content if state.get("messages") else ""
    insights = state.get("insights", [])
    
    prompt = f"""请根据以下分析结果撰写一份数据分析报告:

原始问题: {question}

分析过程与洞察:
{json.dumps(insights, ensure_ascii=False, indent=2)}

请撰写 Markdown 格式的报告，包括:
1. 分析概述
2. 关键发现
3. 数据洞察
4. 建议"""
    
    response = llm.invoke([
        SystemMessage(content="你是一个专业的数据分析报告撰写者。"),
        HumanMessage(content=prompt),
    ])
    
    return {"final_report": response.content, "messages": [response]}


# -----------------------------------------------------------
# 4. 图构建
# -----------------------------------------------------------

def build_data_analyst_graph():
    """构建数据分析 Agent 图。"""
    workflow = StateGraph(dict)
    
    workflow.add_node("planner", planner_node)
    workflow.add_node("sql_writer", sql_writer_node)
    workflow.add_node("sql_executor", sql_executor_node)
    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("reflector", reflector_node)
    workflow.add_node("reporter", reporter_node)
    
    workflow.set_entry_point("planner")
    
    workflow.add_edge("planner", "sql_writer")
    workflow.add_edge("sql_writer", "sql_executor")
    workflow.add_edge("sql_executor", "analyzer")
    workflow.add_edge("analyzer", "reflector")
    
    # reflector → reporter (通过) 或 sql_writer (修正)
    workflow.add_conditional_edges(
        "reflector",
        lambda s: "reporter" if s.get("approved") else "sql_writer",
        {"reporter": "reporter", "sql_writer": "sql_writer"},
    )
    
    workflow.add_edge("reporter", END)
    
    return workflow.compile()


# -----------------------------------------------------------
# 5. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    init_sample_db()
    graph = build_data_analyst_graph()
    
    queries = [
        "分析各产品类别的销售表现，找出最赚钱的产品",
        "哪个区域的销售最好？有什么季节趋势？",
    ]
    
    for query in queries:
        print("\n" + "=" * 70)
        print(f"分析需求: {query}")
        print("=" * 70)
        
        result = graph.invoke({"messages": [HumanMessage(content=query)]})
        
        if "final_report" in result:
            print(f"\n{'='*70}")
            print("分析报告:")
            print(f"{'='*70}")
            print(result["final_report"][:1500])

"""
============================================================
动手实验建议:
1. 用真实 CSV 文件替换示例数据库 (pandas read_csv → SQLite)
2. 添加数据可视化节点: 查询结果自动生成 Matplotlib/Plotly 图表
3. 实现自然语言查询: "过去三个月销量最高的产品是?"
4. 添加多轮对话: 用户可以追问 "能按月份明细展示吗?"
5. 出错回退: SQL 出错时不仅修正 SQL，还可以重新理解问题
============================================================
"""
