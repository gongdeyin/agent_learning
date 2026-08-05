"""
=============================================================================
文件: study_buddy.py (周末项目)
目标: 私人学习助手 Agent — 集成三种记忆系统
学习方式: 把前三天的摘要/RAG/KV 整合到一个 Agent 中，理解记忆的分层架构
=============================================================================

三种记忆的分工:
  短期记忆 (Summarizer): 记住"我们现在在聊什么" — 对话上下文
  长期记忆 (RAG/ChromaDB): 记住"我学过什么" — 知识检索
  KV 记忆 (SQLite): 记住"你是谁/你的偏好" — 用户画像

类比提示:
- Java: StudyBuddy ≈ 一个 Spring Boot App，注入了 3 个 Service
        Summarizer ≈ SessionManager, RAG ≈ KnowledgeBaseService, KV ≈ UserProfileService
- JS:   ≈ Express App 集成了 session + vector DB + Redis
- 设计模式: Facade 模式 — StudyBuddy 是门面，隐藏了三种记忆的复杂性
"""

import os
from typing import Literal
from langchain_deepseek import ChatDeepSeek
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.graph.message import RemoveMessage
from langgraph.prebuilt import ToolNode

# 导入三种记忆模块
from week_04_memory.day01_02.conversation_summarizer import ConversationSummarizer
from week_04_memory.day03_04.rag_agent import retrieve_knowledge, collection  # 复用 ChromaDB
from week_04_memory.day05_07.kv_memory import save_memory, search_memory  # 复用 SQLite KV

# ============================================================
# Python 语法提示:
# 多模块集成: 每个记忆系统是独立模块，Agent 是胶水代码
# Java: @Service class StudyBuddy { @Autowired Summarizer; @Autowired RAG; @Autowired KV; }
# JS:   class StudyBuddy { constructor(summarizer, rag, kv) { ... } }
# ============================================================

# -----------------------------------------------------------
# 1. 工具汇总 — Agent 的"工具箱"
#    Java 类比: List<Tool> toolbox = List.of(tool1, tool2, ...);
# -----------------------------------------------------------

tools = [
    retrieve_knowledge,  # 语义搜索知识库 (ChromaDB)
    save_memory,         # 保存结构化信息 (SQLite)
    search_memory,       # 精确搜索用户信息 (SQLite)
]

# -----------------------------------------------------------
# 2. LLM 配置
# -----------------------------------------------------------

llm = ChatDeepSeek(
    model=os.getenv("DEEPSEEK_MODEL"),
    temperature=0.2,
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
)
llm_with_tools = llm.bind_tools(tools)

# -----------------------------------------------------------
# 3. 系统提示词 — 定义三种记忆的使用场景
# -----------------------------------------------------------

SYSTEM_PROMPT = """你是 "学习伙伴" (Study Buddy)，一个贴心的私人学习助手。

## 你的三种记忆
1. **知识库检索** (`retrieve_knowledge`): 搜索你学过的概念和知识点
2. **用户信息存储** (`save_memory`): 记住用户的名字、偏好、学习进度
3. **用户信息查询** (`search_memory`): 查找已保存的用户信息

## 使用规则
- 用户提到个人信息时，主动调用 save_memory 保存
- 用户问"你还记得..."时，调用 search_memory 查找
- 用户问概念/知识点时，先调用 retrieve_knowledge 查知识库
- 知识库没有的，用自己的知识回答并注明来源
- 用中文回答，语气友善

## 你的能力边界
- ✅ 解释技术概念 (优先查知识库)
- ✅ 记住用户偏好和进度
- ✅ 推荐学习资源
- ❌ 执行代码 (浏览器限制)
- ❌ 访问实时信息 (知识库是静态的)
"""

# -----------------------------------------------------------
# 4. 记忆管理节点 (新增!)
#    每次 Agent 回复后，自动提取并保存重要信息
# -----------------------------------------------------------

# 对话摘要器实例
summarizer = ConversationSummarizer(llm=llm, token_budget=4000)


def memory_manager_node(state: MessagesState) -> dict:
    """记忆管理节点: 在每轮对话后自动提取关键信息保存。
    
    这个节点在 Agent 回复后运行，分析对话内容，自动:
    1. 提取用户偏好 → KV 存储
    2. 更新对话摘要 (token 预算管理)
    
    Java 类比: @PostHandle interceptor — 请求处理完后执行
    JS 类比:   Express middleware after handler
    """
    messages = state.get("messages", [])
    
    # 检查最新一轮对话中是否有值得保存的信息
    if len(messages) >= 2:
        last_user_msg = None
        last_ai_msg = None
        for msg in reversed(messages):
            if last_ai_msg is None and isinstance(msg, AIMessage):
                last_ai_msg = msg
            if last_user_msg is None and isinstance(msg, HumanMessage):
                last_user_msg = msg
        
        if last_user_msg and last_ai_msg:
            # 用 LLM 判断是否有值得保存的偏好信息
            analysis_prompt = f"""分析以下对话，提取用户偏好信息（如名字、喜好、学习目标等）。
如果有值得保存的信息，用以下格式输出（不要保存重复或无关信息）:
SAVE: key::value::category
如果没有，输出: NONE

用户: {last_user_msg.content[:200]}
助手: {last_ai_msg.content[:200]}

分析结果:"""
            
            response = llm.invoke([HumanMessage(content=analysis_prompt)])
            analysis = response.content
            
            if analysis.startswith("SAVE:"):
                info = analysis[5:].strip()
                save_memory.invoke({"info": info})
                print(f"  [自动记忆] {info}")
    
    # 检查并压缩消息 (token 预算管理)
    compressed = summarizer.compress(list(messages))
    
    # MessagesState 会自动追加返回的消息，所以要先删掉旧消息再写入压缩结果
    # 如果压缩后消息数没变（未超预算），就不用动了
    if len(compressed) == len(messages):
        return {}
    removals = [RemoveMessage(id=m.id) for m in messages if m.id]
    return {"messages": removals + list(compressed)}


# -----------------------------------------------------------
# 5. 图节点
# -----------------------------------------------------------

def agent_node(state: MessagesState) -> dict:
    """Agent 节点: 决策下一步行动。"""
    messages = list(state["messages"])
    # 只在开头没有 SystemMessage 时插入一次，避免破坏 tool_calls/ToolMessage 配对
    if not messages or not isinstance(messages[0], SystemMessage):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


def should_continue(state: MessagesState) -> Literal["tools", "memory_manager"]:
    """条件路由: 还有工具要调吗？"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "memory_manager"


# -----------------------------------------------------------
# 6. 构建 Study Buddy 图
# -----------------------------------------------------------

def build_study_buddy_graph():
    """构建三记忆集成的 Agent 图。
    
    图结构:
        START → agent ⇄ tools (工具循环)
                  │
                  ▼
           memory_manager → END
           (保存偏好 + 压缩历史)
    """
    workflow = StateGraph(MessagesState)
    
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(tools))
    workflow.add_node("memory_manager", memory_manager_node)
    
    workflow.set_entry_point("agent")
    
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "memory_manager": "memory_manager",
        }
    )
    
    workflow.add_edge("tools", "agent")
    workflow.add_edge("memory_manager", END)
    
    return workflow.compile()


# -----------------------------------------------------------
# 7. 对话接口
# -----------------------------------------------------------

class StudyBuddy:
    """学习助手对话接口。
    
    Java 类比: @RestController class StudyBuddyController
    JS 类比:   class StudyBuddyChat { async chat(msg) { ... } }
    """
    
    def __init__(self):
        self.graph = build_study_buddy_graph()
        self.messages = []  # 对话历史
    
    def chat(self, user_input: str) -> str:
        """发送消息并获取回复。"""
        self.messages.append(HumanMessage(content=user_input))
        
        result = self.graph.invoke({
            "messages": self.messages,
        })
        
        # 更新对话历史
        self.messages = result["messages"]
        
        # 返回最后一条 AI 回复
        for msg in reversed(self.messages):
            if isinstance(msg, AIMessage) and msg.content:
                return msg.content
        
        return "(无回复)"


# -----------------------------------------------------------
# 8. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    buddy = StudyBuddy()
    
    # 对话演示
    conversations = [
        "你好！我叫小明，正在学习 Python 和 AI Agent 开发。",
        "你还记得我叫什么名字吗？我在学什么？",
        "什么是 LangGraph？它和 LangChain 是什么关系？",
        "我更喜欢用 VS Code，帮我记一下这个偏好。",
        "我最喜欢的学习方式是什么？（提示：查一下记忆）",
    ]
    
    for i, msg in enumerate(conversations, 1):
        print(f"\n{'='*70}")
        print(f"[第 {i} 轮] 用户: {msg}")
        print(f"{'='*70}")
        
        response = buddy.chat(msg)
        print(f"Study Buddy: {response[:500]}")
        print(f"消息数: {len(buddy.messages)}")

"""
============================================================
动手实验建议:
1. 给 memory_manager 添加去重逻辑: 相同偏好不重复保存
2. 实现"遗忘"功能: 用户可以要求删除特定记忆
3. 添加学习计划推荐: 基于 KV 中存储的学习目标，检索知识库推荐路线
4. 对比: 关闭 memory_manager 节点，观察 Agent 是否会"失忆"
5. 统计: 一周内 Agent 自动保存了多少条记忆，精度如何
============================================================
"""
