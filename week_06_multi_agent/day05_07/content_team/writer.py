"""
=============================================================================
文件: writer.py — 内容创作团队: 作家
目标: 定义作家 Agent (将研究和分析转化为可读性强的文章)
=============================================================================

类比提示:
- Java: @Service class WriterAgent — 内容生成的"模板引擎 + AI"
- 作家依赖研究员和分析师的输出，但有自己的写作风格 prompt
"""

from langchain_openai import ChatOpenAI
import os

WRITING_STYLES = {
    "blog": "轻松友好的博客风格，适合普通读者。使用短段落、emoji、类比和问题引导。",
    "report": "正式专业的报告风格，适合商业场景。使用数据、图表描述、结论先行。",
    "tutorial": "教学风格，适合技术文档。使用步骤编号、代码示例、注意事项。",
    "news": "新闻风格，倒金字塔结构，5W1H (Who/What/When/Where/Why/How)。",
}

class WriterAgent:
    """作家 Agent — 将研究+分析转化为不同风格的文章。
    
    Java 类比:
    @Service
    public class WriterAgent {
        private final ChatOpenAI llm;
        private final String defaultStyle = "blog";
        
        public String write(String research, String analysis, String style) { ... }
    }
    """
    
    SYSTEM_PROMPT_TEMPLATE = """你是内容团队的作家。你的任务是:
1. 阅读研究员提供的资料和分析师的洞察
2. 按照指定的风格撰写文章
3. 确保文章: 吸引人、信息准确、结构清晰、行文流畅
4. 适当使用标题、列表、加粗等 Markdown 格式

写作风格要求: {style_description}
目标读者: {audience}
字数: {word_count} 字左右
语言: 中文"""

    def __init__(self):
        # DeepSeek 兼容 OpenAI API 格式，无需换包
        self.llm = ChatOpenAI(
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            temperature=0.7,  # 创意写作需要更高温度
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )

    @property
    def name(self) -> str:
        return "writer"


def create_writer_node(style: str = "blog", audience: str = "技术爱好者", word_count: int = 800):
    """创建作家节点函数。"""
    agent = WriterAgent()
    style_desc = WRITING_STYLES.get(style, WRITING_STYLES["blog"])
    
    def node_fn(state: dict) -> dict:
        from langchain_core.messages import SystemMessage, HumanMessage
        prompt = agent.SYSTEM_PROMPT_TEMPLATE.format(
            style_description=style_desc,
            audience=audience,
            word_count=word_count,
        )
        messages = state.get("messages", [])
        full = list(messages) + [
            SystemMessage(content=prompt),
            HumanMessage(content="请基于以上研究资料和分析洞察，撰写一篇文章。末尾标记 [WRITING_COMPLETE]。"),
        ]
        response = agent.llm.invoke(full)
        return {"messages": [response]}
    
    return node_fn, agent

"""
============================================================
动手实验建议:
1. 添加更多写作风格 (推文、小红书、知乎回答)
2. 让 writer 可以请求研究员补充资料 (添加回退边)
3. 实现自动摘要: 先让 writer 输出 TL;DR (50字摘要)
============================================================
"""
