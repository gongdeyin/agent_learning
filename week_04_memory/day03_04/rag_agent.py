"""
=============================================================================
文件: rag_agent.py
目标: RAG Agent — Agent 能自主检索知识库来回答问题
学习方式: 把 ChromaDB 检索包装为 Tool，让 Agent 自己决定何时查知识库
=============================================================================

类比提示:
- Java: RAG Agent ≈ Spring Service 注入了 Repository
        @Tool retrieve_knowledge ≈ @Repository 的 findSimilar() 方法
- JS:   RAG Agent ≈ Express handler 依赖了一个 vector search service
- 核心: Tool 化 — 把"查数据库"从硬编码逻辑变成 Agent 可调用的工具
        此时 Agent 变成"动态路由"：不一定每次都查 DB，需要时才查
"""

import os

# 强制离线模式：必须在所有 huggingface 相关 import 之前设置
# HF_HUB_OFFLINE: 禁止 huggingface_hub 联网
# TRANSFORMERS_OFFLINE: 禁止 transformers 库联网（sentence-transformers 底层依赖）
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from langchain_deepseek import ChatDeepSeek
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.prebuilt import ToolNode
import chromadb
from chromadb.utils import embedding_functions

# ============================================================
# Python 语法提示:
# 闭包捕获外部变量: 函数内使用的 collection 是外层定义的
#   Java 类比: 匿名内部类捕获 final 变量
#   JS 类比:   箭头函数捕获外层 scope
# ============================================================

# -----------------------------------------------------------
# 1. 初始化 ChromaDB 连接
#    Java 类比: @Autowired private ChromaCollection collection;
# -----------------------------------------------------------

PERSIST_DIR = "./chroma_db"
chroma_client = chromadb.PersistentClient(path=PERSIST_DIR)
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2",
)

# 获取或创建知识库 collection
collection = chroma_client.get_or_create_collection(
    name="agent_knowledge",
    embedding_function=embedding_fn,
)

# 预填充知识库（如果为空）
def seed_knowledge_base():
    """预填充一些知识，确保 Agent 有内容可检索。
    
    Java 类比: data.sql 或 @PostConstruct seedData()
    """
    if collection.count() == 0:
        knowledge = [
            {
                "id": "kb_1",
                "doc": "LangGraph 使用 StateGraph 来构建 Agent。节点是处理函数，边定义转移规则。条件边根据状态动态路由。",
                "meta": {"topic": "LangGraph", "source": "week-03"},
            },
            {
                "id": "kb_2",
                "doc": "Agent 的记忆分三种：短期记忆（对话历史摘要）、长期记忆（向量检索/RAG）、KV 记忆（键值对存储）。",
                "meta": {"topic": "Memory", "source": "week-04"},
            },
            {
                "id": "kb_3",
                "doc": "ChromaDB 是轻量级向量数据库，支持语义搜索。add() 存储文档，query() 检索相似文档。",
                "meta": {"topic": "ChromaDB", "source": "week-04"},
            },
            {
                "id": "kb_4",
                "doc": "RAG（检索增强生成）让 LLM 能访问外部知识库，减少幻觉。流程：query → embedding → search → augment prompt → generate。",
                "meta": {"topic": "RAG", "source": "week-04"},
            },
            {
                "id": "kb_5",
                "doc": "Tool Calling 是 LLM 调用外部工具的能力。OpenAI 的 function calling 是主流实现，LangChain 封装了此能力。",
                "meta": {"topic": "Tool Calling", "source": "week-02"},
            },
        ]
        
        for item in knowledge:
            collection.add(
                documents=[item["doc"]],
                metadatas=[item["meta"]],
                ids=[item["id"]],
            )
        print(f"知识库已填充 {len(knowledge)} 条记录")


# -----------------------------------------------------------
# 2. 定义 RAG 工具 — Agent 的知识检索器
# -----------------------------------------------------------

@tool
def retrieve_knowledge(query: str) -> str:
    """从知识库中检索与查询相关的知识。当你不确定答案或需要查资料时使用。
    
    Args:
        query: 要检索的问题或关键词
    
    Returns:
        检索到的相关知识片段
    """
    results = collection.query(
        query_texts=[query],
        n_results=3,  # 返回 top 3
    )
    
    if not results["documents"][0]:
        return "知识库中未找到相关信息。"
    
    formatted = []
    for i, (doc, meta, dist) in enumerate(zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ), 1):
        formatted.append(
            f"[结果 {i}] 主题: {meta['topic']} | 相关度: {1-dist:.2f}\n{doc}"
        )
    
    return "\n\n".join(formatted)


# -----------------------------------------------------------
# 3. 构建 RAG Agent 图
#    与 basic_graph.py 结构相同，只是工具从天气/计算换成了知识检索
# -----------------------------------------------------------

tools = [retrieve_knowledge]
load_dotenv()

llm= ChatDeepSeek(
    model=os.getenv("DEEPSEEK_MODEL"),
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    temperature=0.1,
)

llm_with_tools = llm.bind_tools(tools)

SYSTEM_PROMPT = """你是一个知识渊博的学习助手。规则:
1. 回答问题时，优先使用 retrieve_knowledge 工具查知识库
2. 如果知识库有相关信息，基于知识库回答并标注来源
3. 如果知识库没有，可以基于你自己的知识回答，但要说明"此信息非来自知识库"
4. 用中文回答，保持简洁"""


def call_model(state: dict) -> dict:
    """Agent 节点: 调用 LLM (可能会触发知识检索)。"""
    messages = list(state["messages"])
    # SystemMessage 只加一次：首次调用时 messages[0] 是 HumanMessage
    # 后续调用 messages[0] 已是 SystemMessage，无需重复插入
    if not messages or not isinstance(messages[0], SystemMessage):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


def should_continue(state: dict) -> str:
    """条件路由: 是否还需要查知识库？"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"


def build_rag_graph():
    """构建 RAG Agent 图。"""
    workflow = StateGraph(MessagesState)
    
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", ToolNode(tools))
    
    workflow.set_entry_point("agent")
    
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {"tools": "tools", "end": END},
    )
    
    workflow.add_edge("tools", "agent")
    
    return workflow.compile()


# -----------------------------------------------------------
# 4. 测试
# -----------------------------------------------------------

if __name__ == "__main__":
    seed_knowledge_base()
    graph = build_rag_graph()
    
    test_queries = [
        "LangGraph 是什么？怎么用它构建 Agent？",
        "Agent 有哪些类型的记忆？",
        "什么是 RAG？它和普通搜索有什么区别？",
        "今天天气怎么样？",  # 知识库中没有 → Agent 应说明
    ]
    
    for query in test_queries:
        print("=" * 70)
        print(f"问题: {query}")
        print("=" * 70)
        
        result = graph.invoke({
            "messages": [HumanMessage(content=query)],
        })
        
        final = result["messages"][-1]
        print(f"\n回答: {final.content[:500]}")
        print(f"消息总数: {len(result['messages'])}")

"""
============================================================
动手实验建议:
1. 在 SYSTEM_PROMPT 中加入"如果连续 2 次检索都不满意，直接用自己的知识回答"
2. 添加第二个知识库 collection（如 code_snippets），Agent 选择合适的 collection 检索
3. 在 retrieve_knowledge 中添加 rerank 逻辑: 检索后让 LLM 判断哪些结果真正相关
4. 实现 hybrid search: ChromaDB 向量搜索 + 关键词 BM25 混合
5. 对比: 有 RAG 和没有 RAG 的 Agent 回答同一问题的准确性差异
============================================================
"""
