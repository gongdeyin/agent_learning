"""
=============================================================================
文件: sequential_collab.py
目标: 顺序协作 — researcher 搜集 → analyst 分析 → (可选) reviewer 审查
学习方式: 理解 Multi-Agent 的流水线模式 — 类似工厂装配线
=============================================================================

图拓扑:
    START → researcher ⇄ tools → analyst ⇄ tools → reviewer → END

类比提示:
- Java: ≈ Spring Integration 的 Pipeline: 
        Gateway → ServiceActivator(researcher) → ServiceActivator(analyst) → ServiceActivator(reviewer)
- JS:   ≈ Gulp pipeline: src.pipe(researcher).pipe(analyst).pipe(reviewer).pipe(dest)
- 与并行协作的区别: 顺序协作 = 各 Agent 依次处理 (B 依赖 A 的输出)
                  并行协作 = 各 Agent 同时处理 (互相独立或互相辩论)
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
# 每个 Agent 阶段的输出成为下一阶段的输入 — 这是"传递"而非"共享"
# Java: stage1.process(input) → stage2.process(stage1Output) → stage3.process(stage2Output)
# ============================================================

# -----------------------------------------------------------
# 1. 工具定义 (研究员用)
# -----------------------------------------------------------

@tool
def web_search(query: str) -> str:
    """搜索网络信息 (Mock)。"""
    db = {
        "新能源汽车": "2026年新能源汽车市场: 全球渗透率达35%，中国占60%份额。比亚迪销量领先，特斯拉Model 3仍是全球最畅销电动车型。",
        "AI 市场": "2026年全球 AI 市场规模达5000亿美元。生成式AI占40%，企业AI Agent部署增长180%。",
        "iPhone": "iPhone 17 Pro Max发布: 搭载A19 Pro芯片，8GB RAM，支持端侧LLM推理。摄像头升级到4800万像素四摄系统。",
    }
    for k, v in db.items():
        if k.lower() in query.lower():
            return v
    return f"关于 '{query}' 的搜索结果: 暂无详细数据。"


@tool
def fetch_details(topic: str) -> str:
    """获取某个话题的详细信息 (Mock)。"""
    detail_db = {
        "比亚迪": "比亚迪2026年Q1销量120万辆，同比增长35%。主力车型海鸥月销超5万辆。海外市场拓展至60+国家。",
        "特斯拉": "特斯拉2026年Q1交付45万辆。Cybertruck年产能达25万辆。FSD v13 在北美全面推广。",
    }
    return detail_db.get(topic, f"{topic} 的详细信息暂不可用。")

researcher_tools = [web_search, fetch_details]

# -----------------------------------------------------------
# 2. LLM 配置 (每个 Agent 独立 LLM)
# -----------------------------------------------------------

researcher_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=os.getenv("OPENAI_API_KEY"))
researcher_llm = researcher_llm.bind_tools(researcher_tools)

analyst_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3, api_key=os.getenv("OPENAI_API_KEY"))

reviewer_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=os.getenv("OPENAI_API_KEY"))

# -----------------------------------------------------------
# 3. 提示词
# -----------------------------------------------------------

RESEARCHER_PROMPT = """你是资深研究员。任务:
1. 搜索用户问题的相关信息
2. 获取关键实体的详细信息
3. 收集到足够数据后输出完整研究报告 (Markdown 格式)
4. 报告末尾标记: [RESEARCH_COMPLETE]"""

ANALYST_PROMPT = """你是高级分析师。任务:
1. 仔细阅读研究员提供的报告
2. 识别关键趋势、模式和洞察
3. 提供战略建议
4. 输出分析报告 (Markdown 格式)
5. 报告末尾标记: [ANALYSIS_COMPLETE]"""

REVIEWER_PROMPT = """你是质量审核员。任务:
1. 审查研究员和分析师的工作
2. 检查: 数据准确性、逻辑一致、是否遗漏关键点
3. 如果通过，输出: REVIEW_PASSED
4. 如果有问题，输出: REVIEW_FAILED: <具体问题>
5. 最后输出质量评分 (1-10)"""

# -----------------------------------------------------------
# 4. 图节点
# -----------------------------------------------------------

def researcher_node(state: dict) -> dict:
    messages = state.get("messages", [])
    full = [SystemMessage(content=RESEARCHER_PROMPT)] + list(messages)
    response = researcher_llm.invoke(full)
    print(f"[Researcher] 输出 {len(response.content)} 字符" if response.content else "[Researcher] 调用工具中...")
    return {"messages": [response]}

def should_continue_research(state: dict) -> Literal["tools", "analyst"]:
    messages = state.get("messages", [])
    if messages:
        last = messages[-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
    return "analyst"

def analyst_node(state: dict) -> dict:
    messages = state.get("messages", [])
    full = list(messages) + [
        SystemMessage(content=ANALYST_PROMPT),
        HumanMessage(content="请分析以上研究报告。"),
    ]
    response = analyst_llm.invoke(full)
    print(f"[Analyst] 输出 {len(response.content)} 字符")
    return {"messages": [response]}

def reviewer_node(state: dict) -> dict:
    messages = state.get("messages", [])
    full = list(messages) + [
        SystemMessage(content=REVIEWER_PROMPT),
        HumanMessage(content="请审核以上研究员报告和分析师分析。"),
    ]
    response = reviewer_llm.invoke(full)
    content = response.content
    
    passed = "REVIEW_PASSED" in content
    
    print(f"[Reviewer] {'✓ 通过' if passed else '✗ 需要改进'}")
    return {"messages": [response], "review_passed": passed}

# -----------------------------------------------------------
# 5. 构建图
# -----------------------------------------------------------

def build_sequential_graph():
    workflow = StateGraph(dict)
    
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("researcher_tools", ToolNode(researcher_tools))
    workflow.add_node("analyst", analyst_node)
    workflow.add_node("reviewer", reviewer_node)
    
    workflow.set_entry_point("researcher")
    
    workflow.add_conditional_edges(
        "researcher", should_continue_research,
        {"tools": "researcher_tools", "analyst": "analyst"},
    )
    workflow.add_edge("researcher_tools", "researcher")
    
    # analyst → reviewer (单向后)
    workflow.add_edge("analyst", "reviewer")
    workflow.add_edge("reviewer", END)
    
    return workflow.compile()

# -----------------------------------------------------------
# 6. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_sequential_graph()
    
    query = "分析新能源汽车市场，重点关注比亚迪和特斯拉的竞争态势"
    
    print("=" * 70)
    print(f"任务: {query}")
    print("=" * 70)
    
    result = graph.invoke({"messages": [HumanMessage(content=query)]})
    
    for i, msg in enumerate(result["messages"]):
        role = type(msg).__name__.replace("Message", "")
        content = getattr(msg, "content", "")[:300]
        if content:
            print(f"\n[{i}] {role}: {content}...")
    
    passed = result.get("review_passed", False)
    print(f"\n审核结果: {'通过 ✓' if passed else '未通过 ✗'}")

"""
============================================================
动手实验建议:
1. 让 reviewer 不通过时回到 analyst (或 researcher) 重新处理
2. 添加并行阶段: researcher 和 data_fetcher 同时工作
3. 给每个 Agent 添加上下文摘要: researcher 的输出太长时自动压缩
4. 统计每个阶段耗时，优化最慢的环节
============================================================
"""
