"""
=============================================================================
文件: two_agent_graph.py
目标: 两个 Agent 节点 — researcher (有搜索工具) + analyst (只有分析提示词)
学习方式: 理解 Multi-Agent 的本质 — 不同节点有不同的工具和提示词
=============================================================================

图拓扑:
    START → researcher ⇄ tools → analyst → END

类比提示:
- Java: Multi-Agent ≈ 微服务架构 — researcher 和 analyst 是独立服务
        researcher ≈ SearchService, analyst ≈ AnalysisService
        它们通过消息 (state) 通信，类似 REST API 的 request/response
- JS:   ≈ 两个 worker threads，各有各的 toolbox
- 关键区别: 单 Agent 只有一个 LLM + 一套工具，Multi-Agent 有多个 LLM 实例 + 各自的工具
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
# 多 Agent 的关键: 每个 Agent 节点可以有自己的 LLM 实例、工具集、系统提示词
# Java: 每个 Agent ≈ 不同的 @Service bean
# JS:   每个 Agent ≈ 不同的 async function
# ============================================================

# -----------------------------------------------------------
# 1. 研究员 (Researcher) 的工具
#    Java 类比: @Service class ResearcherService { SearchTool search; }
# -----------------------------------------------------------

@tool
def web_search(query: str) -> str:
    """搜索网络信息 (Mock)。"""
    db = {
        "AI": "2026年 AI 领域: 多 Agent 协作成主流，Agent-to-Agent 协议标准化推进中。GPT-5 和 Gemini 3.0 是最受关注的两个模型。",
        "Python": "Python 3.13 发布，GIL 变为可选。FastAPI 成为最受欢迎的 Python Web 框架。",
        "经济": "2026 Q2 全球经济增长 2.8%。科技板块涨幅领先，AI 相关投资增长 45%。",
        "iPhone": "最新 iPhone 采用 A19 芯片，支持端侧大模型推理。iOS 20 引入 AgentKit 框架。",
    }
    for k, v in db.items():
        if k.lower() in query.lower():
            return f"关于 '{query}': {v}"
    return f"关于 '{query}': 未找到相关信息，请尝试其他关键词。"


researcher_tools = [web_search]

# -----------------------------------------------------------
# 2. 两个 LLM 实例 (可以不同模型)
#    Java 类比: 两个不同的 HttpClient 实例
# -----------------------------------------------------------

researcher_llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)
researcher_llm = researcher_llm.bind_tools(researcher_tools)

analyst_llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.3,  # 分析师可以稍微有创造性
    api_key=os.getenv("OPENAI_API_KEY"),
)
# 分析师不需要工具 — 它只做分析和总结

# -----------------------------------------------------------
# 3. 两个 Agent 的系统提示词
#    Java 类比: 两个不同的 prompt template
# -----------------------------------------------------------

RESEARCHER_PROMPT = """你是一个信息研究员。你的任务是:
1. 根据用户问题搜索相关信息
2. 使用 web_search 工具获取数据
3. 搜索到足够信息后，用 "研究完成，以下是收集的信息:" 开头输出总结
4. 用中文输出，保持客观，只陈述事实"""

ANALYST_PROMPT = """你是一个数据分析师。你的任务是:
1. 阅读研究员收集的信息
2. 分析数据中的趋势和洞察
3. 给出你的专业判断和建议
4. 用中文输出，Markdown 格式"""

# -----------------------------------------------------------
# 4. 图节点
# -----------------------------------------------------------

def researcher_node(state: dict) -> dict:
    """研究员节点: 搜集信息 (可能会多次调用 web_search)。
    
    Java 类比: SearchService.searchAndCollect(query)
    """
    messages = state.get("messages", [])
    full_messages = [SystemMessage(content=RESEARCHER_PROMPT)] + list(messages)
    response = researcher_llm.invoke(full_messages)
    return {"messages": [response]}


def should_continue_search(state: dict) -> Literal["tools", "analyst"]:
    """研究员还需要搜索吗？还是信息足够了？"""
    messages = state.get("messages", [])
    if not messages:
        return "analyst"
    
    last = messages[-1]
    
    # 有工具调用 → 继续搜索
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    
    return "analyst"


def analyst_node(state: dict) -> dict:
    """分析师节点: 分析研究员收集的信息，输出洞察。
    
    Java 类比: AnalysisService.analyze(collectedData)
    """
    messages = state.get("messages", [])
    
    analyst_input = [
        SystemMessage(content=ANALYST_PROMPT),
        HumanMessage(content="请分析以上研究员收集的所有信息，给出你的专业分析和建议。"),
    ]
    
    full_messages = list(messages) + analyst_input
    response = analyst_llm.invoke(full_messages)
    return {"messages": [response]}


# -----------------------------------------------------------
# 5. 构建图
# -----------------------------------------------------------

def build_two_agent_graph():
    """构建双 Agent 图。
    
    START → researcher ⇄ tools → analyst → END
    
    关键: researcher 和 analyst 是两个独立节点，
    各有自己的 LLM 和工具，互不干扰。
    """
    workflow = StateGraph(dict)
    
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("tools", ToolNode(researcher_tools))
    workflow.add_node("analyst", analyst_node)
    
    workflow.set_entry_point("researcher")
    
    # researcher → tools (继续搜索) 或 analyst (信息够了)
    workflow.add_conditional_edges(
        "researcher",
        should_continue_search,
        {"tools": "tools", "analyst": "analyst"},
    )
    
    workflow.add_edge("tools", "researcher")
    workflow.add_edge("analyst", END)
    
    return workflow.compile()


# -----------------------------------------------------------
# 6. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_two_agent_graph()
    
    queries = [
        "最近 AI 领域有什么重要新闻？分析一下趋势。",
        "研究 iPhone 的最新技术进展，分析其对开发者的影响。",
    ]
    
    for query in queries:
        print("=" * 70)
        print(f"问题: {query}")
        print("=" * 70)
        
        result = graph.invoke({
            "messages": [HumanMessage(content=query)],
        })
        
        # 打印分析结果
        for msg in result["messages"]:
            role = type(msg).__name__.replace("Message", "")
            content = getattr(msg, "content", "")
            if content:
                print(f"\n[{role}]: {content[:400]}")
        
        print(f"\n总消息数: {len(result['messages'])}")

"""
============================================================
动手实验建议:
1. 给 researcher 和 analyst 使用不同的模型 (如 GPT-4 + GPT-4o-mini)
2. 给 analyst 也添加工具 (如 calculate)，让它可以做数值分析
3. 添加第三个 Agent: fact_checker，验证研究员的结果
4. 让 researcher 和 analyst 可以多轮交互 (而非单向 researcher→analyst)
5. 对比: 同样的问题，单 Agent (research+analyze 合并) vs 双 Agent 的结果差异
============================================================
"""
