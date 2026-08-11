"""
=============================================================================
文件: reviewer.py — 内容创作团队: 审校
目标: 定义审校 Agent (检查文章质量，提出修改建议)
=============================================================================

类比提示:
- Java: @Service class ReviewerAgent — CI/CD 中的 lint + test 阶段
- 审校 = 代码审查 (Code Review) 的内容版
"""

from langchain_openai import ChatOpenAI
import os

class ReviewerAgent:
    """审校 Agent — 检查内容质量，确保发布标准。
    
    审查维度:
    1. 事实准确性 — 数据是否正确？
    2. 逻辑一致性 — 论证是否严密？
    3. 语言流畅度 — 表达是否自然？
    4. 格式规范 — Markdown 是否正确？
    5. 受众适配 — 是否符合目标读者？
    """
    
    SYSTEM_PROMPT = """你是内容团队的审校。你的任务是审查作家完成的文章。

审查标准:
1. **准确性**: 数据、事实、引用是否正确？
2. **完整性**: 是否遗漏了研究员提供的重要信息？
3. **可读性**: 语言是否流畅？是否适合目标读者？
4. **格式**: Markdown 格式是否正确？

评判结果:
- 如果文章质量达标，输出: APPROVED
- 如果需要修改，输出: REVISION_NEEDED: <具体修改建议>
- 最后给出 1-10 的质量评分

用中文输出。"""

    def __init__(self):
        # DeepSeek 兼容 OpenAI API 格式，无需换包
        self.llm = ChatOpenAI(
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            temperature=0,  # 审查需要一致性
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )

    @property
    def name(self) -> str:
        return "reviewer"


def create_reviewer_node():
    """创建审校节点函数。"""
    agent = ReviewerAgent()
    
    def node_fn(state: dict) -> dict:
        from langchain_core.messages import SystemMessage, HumanMessage
        messages = state.get("messages", [])
        full = list(messages) + [
            SystemMessage(content=agent.SYSTEM_PROMPT),
            HumanMessage(content="请审查以上完成的文章，按照标准给出评判。"),
        ]
        response = agent.llm.invoke(full)
        content = response.content
        
        approved = "APPROVED" in content
        return {
            "messages": [response],
            "review_approved": approved,
            "review_feedback": content,
        }
    
    return node_fn, agent

"""
============================================================
动手实验建议:
1. 添加自动修正: REVISION_NEEDED 时让 writer 自动修改后再审
2. 多审校协作: 一个审语言，一个审事实
3. 加入查重检查: 对比研究资料和最终文章相似度
============================================================
"""
