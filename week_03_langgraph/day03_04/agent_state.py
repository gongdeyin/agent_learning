"""
=============================================================================
文件: agent_state.py
目标: 定义 AgentState — LangGraph 中数据如何在节点间流动的"护照"
学习方式: 理解 TypedDict + Annotated 如何实现状态累积（追加而非替换）
=============================================================================

类比提示:
- Java: AgentState ≈ 一个不可变的 DTO/Record，每个节点返回新状态
        Annotated[list, operator.add] ≈ @Builder.Default + merge 策略
- JS:   AgentState ≈ Redux Store 的 State 类型定义
        operator.add ≈ 数组的 concat() 而非赋值 (=)
- 核心概念: LangGraph 每个节点接收 state，返回 state 的更新部分
        类似 React 的 setState(prev => ({ ...prev, ...update }))
"""

# ============================================================
# Python 语法提示:
# TypedDict ≈ Java Record / TypeScript interface — 只是类型标注，运行时是 dict
# Annotated[type, metadata] ≈ Java @Annotation / TypeScript 泛型约束
# operator.add ≈ (a, b) => a.concat(b) 在 JS 中 / a.addAll(b) 在 Java 中
# ============================================================

from typing import TypedDict, Annotated, Sequence
import operator
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph, END

# -----------------------------------------------------------
# 1. 定义 AgentState — 图的"数据护照"
#    每个节点读取 state，返回部分更新的 dict
#    LangGraph 用 Annotated 里的 reducer 函数来决定如何合并更新
# -----------------------------------------------------------

class AgentState(TypedDict):
    """Agent 的状态定义。
    
    Java 类比:
    public record AgentState(
        List<Message> messages,  // Annotated[list, operator.add]
        String nextStep          // 普通字段
    ) {}
    
    JS 类比:
    interface AgentState {
        messages: Message[];  // Annotated[list, operator.add]
        nextStep?: string;
    }
    """
    
    # messages: Annotated[list, operator.add]
    #   ↑ operator.add 是关键！它告诉 LangGraph:
    #   "新的 messages 要追加到旧的 messages 后面，而不是替换"
    #   相当于 Java: oldMessages.addAll(newMessages)
    #   相当于 JS:   [...oldMessages, ...newMessages]
    messages: Annotated[Sequence[BaseMessage], operator.add]
    
    # next_step: 普通字段，每次更新会直接替换旧值
    # 相当于 Java: this.nextStep = newNextStep
    # 相当于 JS:   { ...state, nextStep: newValue }
    next_step: str


# -----------------------------------------------------------
# 2. 演示: 验证 Annotated 的追加行为
#    动手实验: 运行这个函数，观察 messages 是追加还是替换
# -----------------------------------------------------------

def demo_state_merge():
    """演示状态合并逻辑 — 不用真实 LLM，纯数据结构实验"""
    from langchain_core.messages import HumanMessage, AIMessage
    
    # 模拟初始状态
    state: AgentState = {
        "messages": [HumanMessage(content="你好")],
        "next_step": "continue",
    }
    print("初始状态:", state)
    
    # 模拟节点返回更新 (只有 messages 新增一条)
    update = {
        "messages": [AIMessage(content="你好！有什么可以帮助你的？")],
    }
    
    # 手动模拟 LangGraph 的合并逻辑
    # Annotated[list, operator.add] 的效果 = 用 operator.add 合并
    merged_messages = state["messages"] + update.get("messages", [])
    print("\n合并后的 messages:", merged_messages)
    print(f"  messages 数量: {len(merged_messages)} (应该是 2)")
    print(f"  [0]: {merged_messages[0].content}")
    print(f"  [1]: {merged_messages[1].content}")
    
    # 对比: 如果没有 operator.add，messages 会被替换而非追加
    without_add = update.get("messages", state["messages"])
    print(f"\n如果没有 Annotated+operator.add: messages 数量 = {len(without_add)} (应该是 1，旧消息丢失!)")


# -----------------------------------------------------------
# 3. 构建最小可行图 (节点 + 条件边)
#    只需要两个节点: agent (调用 LLM) 和 tools (执行工具)
#    + 一条条件边: 判断是否还需要继续调工具
# -----------------------------------------------------------

def build_minimal_graph():
    """构建最小的 Agent + Tools 图骨架。
    
    这个函数展示图的结构，具体实现见 basic_graph.py
    """
    # 创建 StateGraph，指定状态类型
    # Java 类比: StateGraph<AgentState> graph = new StateGraph<>(AgentState.class);
    # JS 类比:   const graph = new StateGraph<AgentState>({ channels: AgentState });
    workflow = StateGraph(AgentState)
    
    # 添加节点 — 每个节点是一个函数
    # Java 类比: workflow.addNode("agent", this::callModel);
    # JS 类比:   workflow.addNode("agent", callModel);
    workflow.add_node("agent", lambda state: state)      # 占位: 实际调用 LLM
    workflow.add_node("tools", lambda state: state)      # 占位: 实际执行工具
    
    # 设置入口点 — 从哪个节点开始执行
    workflow.set_entry_point("agent")
    
    # 添加条件边 — agent 执行完后去哪?
    # Java 类比: switch (state.nextStep) { case "continue": goto tools; default: break; }
    # JS 类比:   state.nextStep === "continue" ? "tools" : END
    workflow.add_conditional_edges(
        "agent",
        lambda state: state.get("next_step", "end"),  # 路由函数
        {
            "continue": "tools",  # 还有工具要调 → tools 节点
            "end": END,           # 完成了 → 结束
        }
    )
    
    # tools 执行完回到 agent
    workflow.add_edge("tools", "agent")
    
    # 编译图 — 把声明式定义编译成可执行的 Runnable
    # Java 类比: graph.compile() ≈ build() / factory.create()
    graph = workflow.compile()
    return graph


# -----------------------------------------------------------
# 4. 主入口
# -----------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("演示 1: 状态合并逻辑")
    print("=" * 60)
    demo_state_merge()
    
    print("\n" + "=" * 60)
    print("演示 2: 最小可行图结构")
    print("=" * 60)
    graph = build_minimal_graph()
    print(f"图已编译: {graph}")
    print("节点:", list(graph.nodes.keys()) if hasattr(graph, 'nodes') else "查看 basic_graph.py 运行示例")

"""
============================================================
动手实验建议:
1. 在 AgentState 中新增一个字段 counter: int，观察它的合并行为 (替换还是追加?)
2. 尝试用 Annotated[list, lambda old, new: old + new] 替代 operator.add
3. 画图: 在白板上画出 agent → tools → agent 的循环，标注 state 如何流转
4. 修改路由函数，让 condition 返回三个可能的值
5. 思考: 如果 messages 不追加，Agent 会失去什么能力? (失去对话记忆!)
============================================================
"""
