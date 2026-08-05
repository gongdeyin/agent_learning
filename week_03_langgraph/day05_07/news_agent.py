"""
=============================================================================
文件: news_agent.py (周末项目)
目标: 科技资讯搜索 Agent — 多节点协作完成搜索→抓取→总结
学习方式: 先理解 basic_graph.py 的 agent/tools 两节点，再扩展为三节点
=============================================================================

图的拓扑:
    
    START → agent → tools → agent → summarizer → END
              ↑_______|        (工具循环)

类比提示:
- Java:  这个图 ≈ Composite Pattern 组合多个 Handler
         agent ≈ Controller, tools ≈ Service, summarizer ≈ Renderer
- JS:    ≈ Express middleware chain: agent → tools → agent → summarizer
- 三阶段处理: 类似 MapReduce — tools 做 Map, summarizer 做 Reduce
"""

import os
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

# 导入本地模块
from week_03_langgraph.day03_04.agent_state import AgentState  # 状态定义
from week_03_langgraph.day05_07.search_tools import web_search, fetch_page  # 搜索工具
from week_03_langgraph.day05_07.summarizer_node import summarize  # 总结节点

# ============================================================
# Python 语法提示:
# 多节点图的设计: 每个节点职责单一（单一职责原则）
# Java: 每个节点 = 一个 @Service bean
# JS:   每个节点 = 一个 async middleware
# ============================================================

# -----------------------------------------------------------
# 1. 工具列表
#    Java 类比: List<Tool> tools = List.of(webSearchTool, fetchPageTool);
# -----------------------------------------------------------
tools = [web_search, fetch_page]

# -----------------------------------------------------------
# 2. LLM 配置
# -----------------------------------------------------------
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.3,  # 略带创造性，让总结更自然
    api_key=os.getenv("OPENAI_API_KEY"),
)
llm_with_tools = llm.bind_tools(tools)

# -----------------------------------------------------------
# 3. 系统提示词
#    Java 类比: 常量类中的 static final String
# -----------------------------------------------------------
AGENT_PROMPT = """你是一个科技资讯助手。当用户询问科技新闻时:
1. 使用 web_search 搜索相关新闻
2. 使用 fetch_page 获取感兴趣文章的详细内容
3. 收集足够信息后，说 "我已完成信息收集" 来触发总结
请用中文回答。"""

SUMMARIZER_PROMPT = """你是一个专业的科技新闻编辑。请根据收集到的信息:
1. 按重要性排序，列出 Top 3-5 条新闻
2. 每条包含: 标题、一句话摘要、关键数据
3. 最后给出综合趋势分析
用 Markdown 格式输出。"""

# -----------------------------------------------------------
# 4. 节点函数
# -----------------------------------------------------------

def agent_node(state: AgentState) -> dict:
    """Agent 节点: 决策下一步行动（搜索 or 抓取 or 结束）。
    
    Java 类比: Controller/Dispatcher — 接收请求，决定调用哪个 Service
    """
    messages = state["messages"]
    full_messages = [SystemMessage(content=AGENT_PROMPT)] + list(messages)
    response = llm_with_tools.invoke(full_messages)
    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "summarizer"]:
    """条件路由: Agent 还需要工具吗？
    
    判断逻辑:
    1. 如果 LLM 调用了工具 → 去 tools 节点
    2. 如果 LLM 说收集完成 → 去 summarizer 节点
    
    Java 类比: Guard.evaluate() 方法
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    # 检查是否有 tool_calls
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    # 检查是否表示收集完成
    content = getattr(last_message, "content", "")
    if "信息收集" in content and ("完成" in content or "足够" in content):
        return "summarizer"
    
    # 默认继续 agent 循环（但通过条件边返回 tools 或 summarizer）
    return "summarizer"


def summarizer_node(state: AgentState) -> dict:
    """总结节点: 将收集到的信息压缩为结构化报告。
    
    Java 类比: Renderer/View — 把 Model 数据渲染为最终输出
    JS 类比:   template engine — 把数据填入模板
    """
    messages = state["messages"]
    # 构建总结请求
    summary_prompt = [
        SystemMessage(content=SUMMARIZER_PROMPT),
        HumanMessage(content="请根据以上收集的信息，生成科技新闻总结报告。"),
    ]
    # 把所有历史消息 + 总结 prompt 一起发给 LLM
    all_messages = list(messages) + summary_prompt
    response = llm.invoke(all_messages)  # 总结不需要工具
    return {"messages": [response]}


# -----------------------------------------------------------
# 5. 构建图
# -----------------------------------------------------------

def build_news_graph():
    """构建新闻 Agent 图。
    
    图结构:
        START
          │
          ▼
       ┌───────┐   tool_calls   ┌───────┐
       │ agent │───────────────►│ tools │
       │       │                │       │
       └───┬───┘                └───┬───┘
           │ 收集完成               │
           ▼                        │
       ┌──────────┐                │
       │summarizer│                │
       │          │                │
       └────┬─────┘                │
            │                      │
            ▼                      ▼
           END          (tools 回到 agent)
    """
    workflow = StateGraph(AgentState)
    
    # 注册节点
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(tools))
    workflow.add_node("summarizer", summarizer_node)
    
    workflow.set_entry_point("agent")
    
    # 条件边: agent → tools 或 summarizer
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "summarizer": "summarizer",
        }
    )
    
    # tools 执行完回到 agent (循环直到收集完成)
    workflow.add_edge("tools", "agent")
    
    # summarizer 执行完结束
    workflow.add_edge("summarizer", END)
    
    return workflow.compile()


# -----------------------------------------------------------
# 6. 运行测试
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_news_graph()
    
    queries = [
        "最近有什么AI领域的重大新闻？",
        "OpenAI 最近发布了什么新产品？",
    ]
    
    for query in queries:
        print("=" * 70)
        print(f"查询: {query}")
        print("=" * 70)
        
        result = graph.invoke({
            "messages": [HumanMessage(content=query)],
        })
        
        # 打印最终总结
        final_msg = result["messages"][-1]
        print(f"\n{'='*70}")
        print("最终报告:")
        print(f"{'='*70}")
        print(final_msg.content)
        print(f"\n共生成 {len(result['messages'])} 条消息\n")

"""
============================================================
动手实验建议:
1. 修改 SUMMARIZER_PROMPT，让输出格式变成 JSON
2. 添加第三个工具: save_to_file(content, filename) 保存报告
3. 调整 agent 节点的循环退出条件 — 限制最多 3 轮搜索
4. 在 should_continue 中添加计数器，防止死循环
5. 尝试在 summarizer 之后再加一个 translator 节点做翻译
6. 用 graph.stream() 观察每个节点的输入输出
============================================================
"""
