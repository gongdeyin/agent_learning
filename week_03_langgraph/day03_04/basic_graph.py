"""
=============================================================================
文件: basic_graph.py (Hand-type Core)
目标: 完整的手写 StateGraph Agent — 理解 LangGraph 状态机模式
学习方式: 先读懂 agent_state.py 的状态定义，再这里手动组装每个节点
=============================================================================

类比提示:
- Java: StateGraph ≈ Spring StateMachine — 状态机模式的声明式实现
        节点 ≈ StateHandler (处理特定状态)
        边 ≈ Transition (状态转移规则)
        条件边 ≈ ChoiceState + Guard (if/else 路由)
- JS:   StateGraph ≈ XState 状态机库
        节点 ≈ state.invoke / 边 ≈ on + target
- 核心: 图执行 = 状态在节点间"跳转"，每次跳转都可能修改状态
"""

import os
import json
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from week_03_langgraph.day03_04.agent_state import AgentState  # 复用前一天定义的状态

# ============================================================
# Python 语法提示:
# Literal["a", "b"] ≈ Java enum / TypeScript 字面量联合类型
# 用于条件边的路由键，确保返回值是预定义的几个选项之一
# ============================================================

# -----------------------------------------------------------
# 1. 定义工具
#    Java 类比: 实现 Tool 接口的类
#    JS 类比:   带 schema 的 async function
# -----------------------------------------------------------

@tool
def get_weather(location: str) -> str:
    """查询指定城市的实时天气信息。"""
    weather_db = {
        "北京": "晴天，28°C",
        "上海": "多云，31°C",
        "深圳": "雷阵雨，26°C",
    }
    return weather_db.get(location, f"未找到 {location} 的天气数据")


@tool
def calculate(expression: str) -> str:
    """执行数学计算。"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算出错: {e}"


# 工具字典: 按名称索引，方便 ToolNode 查找
tools = [get_weather, calculate]
tools_by_name = {t.name: t for t in tools}

# -----------------------------------------------------------
# 2. 绑定工具到 LLM
#    bind_tools() ≈ Java: llm.registerTools(tools)
#    ≈ JS:    llm.bind({ tools: [...] })
#    告诉 LLM "你可以调用这些函数"，LLM 输出会包含 function_call
# -----------------------------------------------------------

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)
llm_with_tools = llm.bind_tools(tools)

# -----------------------------------------------------------
# 3. 定义节点函数
#    Java 类比: 每个节点 = 状态机的一个 State Handler
#    输入: state (当前状态)  →  输出: dict (状态更新)
# -----------------------------------------------------------

# 系统提示词 — 告诉 LLM 它的角色和行为
SYSTEM_PROMPT = """你是一个有用的助手。你可以使用工具来获取信息。
当用户问天气时，使用 get_weather 工具。
当用户要求计算时，使用 calculate 工具。
用中文回答。"""


def call_model(state: AgentState) -> dict:
    """Agent 节点: 调用 LLM 生成响应。
    
    Java 类比:
    public AgentState handleAgentState(AgentState state) {
        var messages = new ArrayList<>(state.messages());
        messages.add(0, new SystemMessage(SYSTEM_PROMPT));
        var response = llm.invoke(messages);
        return AgentState.builder()
            .messages(List.of(response))
            .build();
    }
    
    JS 类比:
    async function callModel(state) {
        const messages = [new SystemMessage(SYSTEM_PROMPT), ...state.messages];
        const response = await llm.invoke(messages);
        return { messages: [response] };  // 追加到历史
    }
    """
    messages = state["messages"]
    # 在消息列表最前面插入系统提示词
    full_messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
    response = llm_with_tools.invoke(full_messages)
    # 返回 dict，LangGraph 用 Annotated 里的 reducer 合并
    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """条件边路由: 判断 agent 节点后去哪。
    
    Java 类比: Guard 条件判断
    public String evaluate(AgentState state) {
        var lastMsg = state.messages().getLast();
        if (lastMsg instanceof AIMessage && lastMsg.hasToolCalls()) {
            return "tools";  // 转移去 tools 节点
        }
        return "end";  // 对话结束
    }
    
    JS 类比:
    function shouldContinue(state) {
        const lastMsg = state.messages.at(-1);
        return lastMsg.tool_calls?.length > 0 ? "tools" : "end";
    }
    """
    messages = state["messages"]
    last_message = messages[-1]  # 取最后一条消息
    
    # 如果 LLM 决定调用工具，last_message 会有 tool_calls
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"


# -----------------------------------------------------------
# 4. 构建图 — 组装状态机
#    Java 类比: 用 Builder 模式构建 StateMachine
#    JS 类比:   const machine = createMachine({ states: {...} })
# -----------------------------------------------------------

def build_graph():
    """构建完整的 Agent + Tools 图。
    
    图的拓扑结构:
    
       START
         │
         ▼
      ┌───────┐    tool_calls?    ┌───────┐
      │ agent │ ─────────────────►│ tools │
      │       │                   │       │
      └───┬───┘                   └───┬───┘
          │   no tool_calls           │
          ▼                           │
         END ◄────────────────────────┘
                   (return)
    """
    # Step 1: 创建图
    # Java: StateGraph<AgentState> workflow = new StateGraph<>(AgentState.class);
    workflow = StateGraph(AgentState)
    
    # Step 2: 添加节点
    # Java: workflow.addNode("agent", this::callModel);
    # JS:   workflow.addNode("agent", callModel);
    workflow.add_node("agent", call_model)
    
    # ToolNode 是 LangGraph 内置的工具执行节点
    # 它自动: 1) 解析 AIMessage 中的 tool_calls
    #          2) 逐一执行对应工具
    #          3) 生成 ToolMessage 结果
    workflow.add_node("tools", ToolNode(tools))
    
    # Step 3: 设置入口
    workflow.set_entry_point("agent")
    
    # Step 4: 添加条件边 — 从 agent 出发，根据 should_continue 结果路由
    # Java: workflow.addTransition("agent", this::shouldContinue,
    #         Map.of("tools", "tools", "end", END));
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",  # 需要工具 → 去 tools 节点
            "end": END,        # 完成了 → 结束
        }
    )
    
    # Step 5: 添加普通边 — tools 执行完总是回到 agent
    # Java: workflow.addTransition("tools", "agent");
    workflow.add_edge("tools", "agent")
    
    # Step 6: 编译 — 把声明式描述变成可执行图
    # Java: return workflow.compile();
    return workflow.compile()


# -----------------------------------------------------------
# 5. 运行测试
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_graph()
    
    # 测试 1: 简单天气查询
    print("=" * 60)
    print("测试 1: 单次工具调用 (天气查询)")
    print("=" * 60)
    
    initial_state = {
        "messages": [HumanMessage(content="北京天气怎么样？")],
    }
    
    # invoke: 一次性运行完整个图
    # Java 类比: stateMachine.start(initialState);
    # JS 类比:   await interpreter.start(initialContext);
    result = graph.invoke(initial_state)
    
    # 打印所有消息 — 观察 Thought → Action → Observation 的完整链路
    for i, msg in enumerate(result["messages"]):
        msg_type = type(msg).__name__
        content = getattr(msg, "content", "")
        tool_calls = getattr(msg, "tool_calls", None)
        
        print(f"\n[消息 {i}] {msg_type}")
        if content:
            print(f"  内容: {content[:200]}")
        if tool_calls:
            for tc in tool_calls:
                print(f"  工具调用: {tc['name']}({json.dumps(tc.get('args', {}), ensure_ascii=False)})")
    
    print(f"\n总消息数: {len(result['messages'])}")
    print(f"最终回答: {result['messages'][-1].content}")
    
    # 测试 2: 多步推理 (需要多次工具调用)
    print("\n" + "=" * 60)
    print("测试 2: 多步推理")
    print("=" * 60)
    
    result2 = graph.invoke({
        "messages": [HumanMessage(content="北京和深圳的天气分别是多少？把深圳温度数字提取出来乘以2")],
    })
    print(f"\n总消息数: {len(result2['messages'])}")
    print(f"最终回答: {result2['messages'][-1].content[:300]}")

"""
============================================================
动手实验建议:
1. 在 graph.invoke 前后打印时间戳，统计每个节点的耗时
2. 新增第三个工具 (如 get_time)，更新 tools 列表和 should_continue
3. 修改 SYSTEM_PROMPT，让 Agent 只能说中文且拒绝回答政治问题
4. 尝试用 graph.stream(initial_state) 逐节点观察状态变化
5. 断点调试: 在 call_model 函数中打断点，观察 state["messages"] 的内容
6. 对比: 手动实现 ToolNode 的逻辑 (解析 tool_calls → 执行 → 生成 ToolMessage)
============================================================
"""
