"""
=============================================================================
文件: analyst.py — 内容创作团队: 分析师
目标: 定义分析师 Agent (分析研究员的资料，提供深度洞察)
=============================================================================

类比提示:
- Java: @Service class AnalystAgent implements TeamMember
- 角色定位: 研究员提供"是什么"，分析师回答"为什么重要"和"怎么用"
"""

from langchain_openai import ChatOpenAI
import os

class AnalystAgent:
    """分析师 Agent — 解读研究数据，提供战略洞察。
    
    不需要工具 — 分析师的核心能力是推理而非信息获取。
    """
    
    SYSTEM_PROMPT = """你是内容团队的分析师。你的任务是:
1. 仔细阅读研究员提供的研究简报
2. 分析数据中的趋势、模式和关键洞察
3. 评估信息的重要性和可信度
4. 提供 3-5 个关键要点 (Key Takeaways)
5. 输出结构化的分析报告 (Markdown 格式)
6. 末尾标记 [ANALYSIS_COMPLETE]
7. 用中文"""

    def __init__(self):
        # DeepSeek 兼容 OpenAI API 格式，无需换包
        self.llm = ChatOpenAI(
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            temperature=0.3,  # 分析需要一定灵活度
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )

    @property
    def name(self) -> str:
        return "analyst"


def create_analyst_node():
    """创建分析师节点函数。"""
    agent = AnalystAgent()
    
    def node_fn(state: dict) -> dict:
        from langchain_core.messages import SystemMessage, HumanMessage
        messages = state.get("messages", [])
        full = list(messages) + [
            SystemMessage(content=agent.SYSTEM_PROMPT),
            HumanMessage(content="请分析以上研究简报，提取关键洞察。"),
        ]
        response = agent.llm.invoke(full)
        return {"messages": [response]}
    
    return node_fn, agent

"""
============================================================
动手实验建议:
1. 给分析师添加数据可视化能力 (生成 ASCII chart)
2. 添加 SWOT 分析模板: 强制输出 Strengths/Weaknesses/Opportunities/Threats
============================================================
"""
