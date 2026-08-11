"""
=============================================================================
文件: researcher.py — 内容创作团队: 研究员
目标: 定义研究员 Agent (搜集资料和事实)
=============================================================================

类比提示:
- Java: @Service class ResearcherAgent implements TeamMember
- JS:   export const researcherAgent = createAgent({ role: "researcher", ... })
"""

from langchain_openai import ChatOpenAI
from langchain.tools import tool
import os

# -----------------------------------------------------------
# 研究员专属工具
# -----------------------------------------------------------

@tool
def web_search(query: str) -> str:
    """搜索网络信息。"""
    db = {
        "5G": "5G 技术已覆盖全球 60% 人口。6G 研发启动，预计 2030 商用。5G+AI 边缘计算是当前热点。",
        "AI Agent": "2026年 AI Agent 市场规模达 800 亿美元。多 Agent 系统和 Agent 间通信协议是主要趋势。",
        "Apple": "Apple 2026 WWDC 发布了 iOS 20，重点功能包括 AgentKit、端侧 LLM、跨设备 AI 协同。",
        "Vision Pro": "Apple Vision Pro 2 发布，重量减轻 30%，售价降至 $2499。visionOS 3 支持 AI 空间计算。",
    }
    for k, v in db.items():
        if k.lower() in query.lower():
            return v
    return f"[搜索: '{query}'] 暂无详细数据，建议尝试相关关键词。"


@tool
def fetch_article(url: str) -> str:
    """获取指定 URL 的文章内容 (Mock)。"""
    articles = {
        "techcrunch.com": "TechCrunch: AI Agent 创业公司在 2026 Q1 获得总计 45 亿美元融资。",
        "wired.com": "WIRED: 深度报道 — AI 如何改变软件开发流程，Agent 辅助编程成为主流。",
    }
    for domain, content in articles.items():
        if domain in url:
            return content
    return f"[抓取: {url}] 内容暂不可用。"


# -----------------------------------------------------------
# 研究员 Agent 定义
# -----------------------------------------------------------

class ResearcherAgent:
    """研究员 Agent — 负责搜集和整理信息。
    
    Java 类比:
    @Service
    public class ResearcherAgent {
        private final ChatOpenAI llm;
        private final List<Tool> tools;
        
        public String research(String topic) { ... }
    }
    """
    
    SYSTEM_PROMPT = """你是内容团队的研究员。你的任务是:
1. 根据给定的主题，搜索相关信息
2. 抓取重要文章的详细内容
3. 整理为结构化的研究简报
4. 用 Markdown 格式输出，末尾标记 [RESEARCH_COMPLETE]
5. 用中文"""

    def __init__(self):
        # DeepSeek 兼容 OpenAI API 格式，无需换包；researcher 需要 tool calling，
        # 必须用 deepseek-chat (deepseek-reasoner 不支持工具调用)
        self.llm = ChatOpenAI(
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"), temperature=0,
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )
        self.tools = [web_search, fetch_article]
        self.llm_with_tools = self.llm.bind_tools(self.tools)

    @property
    def name(self) -> str:
        return "researcher"


def create_researcher_node():
    """创建研究员节点函数 (用于 LangGraph)。
    
    Returns:
        节点函数: state → dict (状态更新)
    """
    agent = ResearcherAgent()
    
    def node_fn(state: dict) -> dict:
        from langchain_core.messages import SystemMessage
        messages = state.get("messages", [])
        full = [SystemMessage(content=agent.SYSTEM_PROMPT)] + list(messages)
        response = agent.llm_with_tools.invoke(full)
        return {"messages": [response]}
    
    return node_fn, agent

"""
============================================================
动手实验建议:
1. 替换 web_search mock 为真实 Tavily API
2. 添加信息来源可信度评分
3. 研究员输出用 JSON schema 约束格式
============================================================
"""
