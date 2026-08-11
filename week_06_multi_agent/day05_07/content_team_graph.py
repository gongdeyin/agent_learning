"""
=============================================================================
文件: content_team_graph.py (周末项目)
目标: 内容创作团队编排图 — 含 interrupt 人工确认暂停点 (reviewer 之前)
学习方式: 把四个 Agent (researcher/analyst/writer/reviewer) 编排为流水线
=============================================================================

图拓扑 (含 interrupt):
    START → researcher ⇄ researcher_tools        (有 tool_calls 时 ReAct 循环)
             │
             └──(无 tool_calls)──→ analyst → writer → [interrupt] → reviewer
                                                          ↑            │
                                                          │ (不通过)    │ (通过)
                                                          └──── writer ←┘ → END

    // 说明:
    // 1. interrupt 是 reviewer 之前的暂停点 (interrupt_before=["reviewer"]),
    //    不是独立节点; researcher 每次只走一条条件边 (互斥路由)。
    // 2. researcher_tools 执行完必回 researcher (add_edge 第 108 行):
    //    工具结果作为 ToolMessage 追加进 messages (Reducer 合并),
    //    researcher 带上下文重跑 = 汇总; 无 tool_calls 才退出循环 → analyst。
    // mermaid:
    //   flowchart TD
    //     START --> researcher
    //     researcher -->|"有 tool_calls"| researcher_tools
    //     researcher_tools --> researcher
    //     researcher -->|"无 tool_calls"| analyst
    //     analyst --> writer
    //     writer --> reviewer
    //     reviewer -->|"不通过"| writer
    //     reviewer -->|"通过"| END

类比提示:
- Java: ContentTeamGraph ≈ Spring Integration Flow + Human Task (Camunda BPM)
        interrupt ≈ 工作流中的"人工审批节点"
- JS:   ≈ CI/CD pipeline with manual approval gate
- interrupt 的意义: 不是所有任务都适合全自动，有些需要人来确认
"""

import os
from typing import Annotated, Literal, TypedDict
from dotenv import load_dotenv
load_dotenv()  # 自动加载项目根目录 .env, 无需手动 export DEEPSEEK_API_KEY

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage

# 导入团队四成员
from week_06_multi_agent.day05_07.content_team.researcher import create_researcher_node, ResearcherAgent
from week_06_multi_agent.day05_07.content_team.analyst import create_analyst_node, AnalystAgent
from week_06_multi_agent.day05_07.content_team.writer import create_writer_node, WriterAgent
from week_06_multi_agent.day05_07.content_team.reviewer import create_reviewer_node, ReviewerAgent

# ============================================================
# Python 语法提示:
# LangGraph 的 interrupt: graph.compile(checkpointer=..., interrupt_before=["node_name"])
# 在执行 node_name 之前暂停，等待人工输入 (或 API 触发继续)
# Java: ≈ Camunda BPM 的 User Task / JS: ≈ await userInput()
# ============================================================

# -----------------------------------------------------------
# 1. 创建各 Agent 节点
# -----------------------------------------------------------

researcher_fn, researcher_agent = create_researcher_node()
analyst_fn, analyst_agent = create_analyst_node()
writer_fn, writer_agent = create_writer_node(style="blog")
reviewer_fn, reviewer_agent = create_reviewer_node()

# -----------------------------------------------------------
# 2. 条件边
# -----------------------------------------------------------

def should_continue_research(state: dict) -> Literal["tools", "analyst"]:
    """研究员还需要工具吗？"""
    messages = state.get("messages", [])
    if messages:
        last = messages[-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
    return "analyst"


def should_revise(state: dict) -> Literal["writer", "end"]:
    """审校不通过 → 回 writer 修改？还是直接结束？"""
    if state.get("review_approved", False):
        return "end"
    
    # 检查是否已经修改过 (防止无限循环)
    revision_count = state.get("revision_count", 0)
    max_revisions = state.get("max_revisions", 2)
    
    if revision_count >= max_revisions:
        print(f"[Controller] 已达最大修改次数 ({max_revisions})，强制通过")
        return "end"
    
    return "writer"


# -----------------------------------------------------------
# 3. 构建编排图
# -----------------------------------------------------------

class ContentState(TypedDict):
    """内容团队工作流状态。

    messages 用 add_messages reducer 追加合并 —— 关键!
    默认 dict 的 reducer 是"覆盖"，ToolMessage 会覆盖掉
    前面带 tool_calls 的 AIMessage，导致 ReAct 循环消息链断裂
    (DeepSeek 严格校验会报 400，OpenAI 宽容不报错)。
    """
    messages: Annotated[list, add_messages]
    review_approved: bool
    revision_count: int
    review_feedback: str
    max_revisions: int


def build_content_team_graph(enable_human_review: bool = True):
    """构建内容创作团队图。
    
    Args:
        enable_human_review: 是否在 reviewer 后启用人工确认
    """
    workflow = StateGraph(ContentState)
    
    # 注册节点
    workflow.add_node("researcher", researcher_fn)
    workflow.add_node("researcher_tools", ToolNode(researcher_agent.tools))
    workflow.add_node("analyst", analyst_fn)
    workflow.add_node("writer", writer_fn)
    workflow.add_node("reviewer", reviewer_fn)
    
    workflow.set_entry_point("researcher")
    
    # researcher → tools (循环) 或 analyst
    workflow.add_conditional_edges(
        "researcher",
        should_continue_research,
        {"tools": "researcher_tools", "analyst": "analyst"},
    )
    workflow.add_edge("researcher_tools", "researcher")
    
    # 流水线: analyst → writer → reviewer
    workflow.add_edge("analyst", "writer")
    workflow.add_edge("writer", "reviewer")
    
    # reviewer → writer (修改) 或 END (通过)
    workflow.add_conditional_edges(
        "reviewer",
        should_revise,
        {"writer": "writer", "end": END},
    )
    
    # 编译图
    checkpointer = MemorySaver()
    
    if enable_human_review:
        # 在 reviewer 节点之前暂停，让人来审核内容
        # 实际运行时需要两次 invoke:
        # 1. graph.invoke(..., config) → 运行到 writer，暂停
        # 2. graph.invoke(None, config) → 从暂停点继续到 reviewer
        return workflow.compile(
            checkpointer=checkpointer,
            interrupt_before=["reviewer"],  # 人工确认点
        )
    else:
        return workflow.compile(checkpointer=checkpointer)


# -----------------------------------------------------------
# 4. 运行示例
# -----------------------------------------------------------

def run_content_team(topic: str, enable_review: bool = False):
    """运行内容创作团队。
    
    流程说明:
    1. graph.invoke 运行到 writer 完成 → 自动暂停在 reviewer 前
    2. 人工查看 writer 的输出 → 决定继续或要求修改
    3. graph.invoke(None) 继续执行 reviewer → END
    """
    graph = build_content_team_graph(enable_human_review=enable_review)
    
    config = {"configurable": {"thread_id": f"content-{topic[:10]}"}}
    
    print("=" * 70)
    print(f"创作主题: {topic}")
    print("=" * 70)
    
    # 初始调用
    initial_state = {"messages": [HumanMessage(content=f"请就以下主题展开内容创作: {topic}")]}
    
    if enable_review:
        # 带人工确认的流程
        print("\n>>> 第一阶段: 研究 → 分析 → 写作 (自动)")
        result = graph.invoke(initial_state, config)
        
        print("\n>>> 写作完成。请审核以下内容 (在现实中这是人工确认点):")
        for msg in result.get("messages", []):
            if isinstance(msg, AIMessage) and "[WRITING_COMPLETE]" in (msg.content or ""):
                print(msg.content[:500])
        
        print("\n>>> 第二阶段: 审校 → 完成")
        # 模拟人工确认并继续
        final_result = graph.invoke(None, config)
        
        print("\n>>> 最终审核结果:")
        print(final_result.get("review_feedback", "无反馈")[:500])
    else:
        # 全自动流程
        result = graph.invoke(initial_state, config)
        print(f"\n执行完成，共 {len(result.get('messages', []))} 条消息")
        if result.get("review_feedback"):
            print(f"\n审核反馈: {result['review_feedback'][:500]}")


if __name__ == "__main__":
    # 全自动模式演示
    run_content_team("2026年AI Agent的发展趋势", enable_review=True)
    
    print("\n" + "#" * 70)
    print("# 带人工确认模式说明")
    print("#" * 70)
    print("""
    若启用 enable_review=True:
    1. 图会自动运行 researcher → analyst → writer
    2. 在 reviewer 节点前暂停
    3. 人工查看 writer 的输出
    4. 调用 graph.invoke(None, config) 继续
    5. reviewer 执行后，不通过则回到 writer 修改
    """)

"""
============================================================
动手实验建议:
1. 启用 interrupt，体验人工确认的完整流程
2. 给每个 Agent 添加"补充资料请求"消息类型 (writer → researcher)
3. 用不同的 thread_id 并行创建多篇文章
4. 添加 human feedback 解析: 人工在 interrupt 点可以输入修改建议
5. 增加最终发布节点: 通过审校后自动格式化为 HTML/PDF
============================================================
"""
