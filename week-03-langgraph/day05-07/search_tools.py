"""
=============================================================================
文件: search_tools.py
目标: 搜索工具实现 — web_search + fetch_page
学习方式: 先用 mock 数据理解工具接口，后续替换为真实 API (Tavily/Bing)
=============================================================================

类比提示:
- Java: 每个工具函数 ≈ 一个 @Component bean 的 public 方法
        @Tool 注解 ≈ @Service + OpenAPI @Operation 的组合
- JS:   每个工具 ≈ 一个 async function，有明确的输入/输出 schema
- 设计模式: Strategy 模式 — 目前是 MockStrategy，后续可换 RealAPIStrategy
"""

from langchain.tools import tool

# ============================================================
# Python 语法提示:
# @tool 装饰器做三件事:
# 1. 从函数签名自动推断输入 schema (location: str → {type: string})
# 2. 从 docstring 生成工具描述 (给 LLM 看的"说明书")
# 3. 包装为 BaseTool，可被 LangGraph 的 ToolNode 执行
# Java: @Tool ≈ 同时完成 @Schema + @Description + implements Tool
# ============================================================

# Mock 数据库 — 模拟搜索引擎的返回结果
# Java 类比: MockRepository / JS 类比: mock data in test fixtures
MOCK_NEWS_DB = {
    "AI": [
        {
            "title": "OpenAI 发布 GPT-5，推理能力大幅提升",
            "url": "https://example.com/gpt5-announcement",
            "snippet": "OpenAI 于本周发布了 GPT-5 模型，在数学推理和代码生成方面取得了突破性进展。GPT-5 采用全新的 MoE（混合专家）架构，参数量达到 10 万亿。",
        },
        {
            "title": "Google DeepMind 推出 Gemini 3.0",
            "url": "https://example.com/gemini-3",
            "snippet": "DeepMind 的 Gemini 3.0 在多模态理解方面创下新纪录，在 MMLU 基准测试中得分 92.3%。新模型支持 100 万 token 上下文窗口。",
        },
        {
            "title": "Anthropic Claude 4 发布，强调安全性",
            "url": "https://example.com/claude-4",
            "snippet": "Anthropic 发布 Claude 4，重点加强了对有害内容的识别能力。新模型在 Constitutional AI 框架下训练，减少了幻觉问题。",
        },
    ],
    "OpenAI": [
        {
            "title": "OpenAI 发布 GPT-5",
            "url": "https://example.com/gpt5",
            "snippet": "GPT-5 在推理、编码和多语言能力上全面超越前代。",
        },
        {
            "title": "OpenAI 推出 Sora 2.0 视频生成模型",
            "url": "https://example.com/sora-2",
            "snippet": "Sora 2.0 支持 4K 60fps 视频生成，单次可生成最长 5 分钟的视频。",
        },
    ],
    "default": [
        {
            "title": "2026 年科技趋势展望",
            "url": "https://example.com/trends",
            "snippet": "AI Agent、量子计算、脑机接口成为 2026 年最受关注的三大技术方向。",
        },
    ],
}

# 模拟网页内容数据库
MOCK_PAGE_CONTENT = {
    "https://example.com/gpt5-announcement": """
    OpenAI GPT-5 发布公告 (2026年6月)
    
    OpenAI 今日正式发布 GPT-5，这是其新一代大语言模型。核心亮点包括:
    
    1. 推理能力: 在 GSM8K 数学推理测试中达到 98.5% 准确率
    2. 代码生成: 在 HumanEval 测试中达到 95.2% pass@1
    3. 多语言: 支持 100+ 种语言的自然交互
    4. 多模态: 原生支持图像、音频、视频输入
    5. 架构: 采用 MoE 混合专家架构，10万亿参数
    6. 价格: API 调用成本比 GPT-4 降低 60%
    
    该模型已通过 API 向开发者开放。
    """,
    "https://example.com/gemini-3": """
    Google DeepMind Gemini 3.0 发布
    
    Gemini 3.0 是 Google DeepMind 最新多模态模型:
    
    - 上下文窗口: 100 万 token
    - MMLU 得分: 92.3%
    - 原生支持: 文本、图像、音频、视频、代码
    - 应用场景: 科学研究、医疗诊断、教育辅助
    """,
}


# -----------------------------------------------------------
# 工具 1: 网络搜索
# -----------------------------------------------------------

@tool
def web_search(query: str) -> str:
    """搜索科技新闻。输入搜索关键词，返回相关新闻列表（标题+URL+摘要）。
    
    Args:
        query: 搜索关键词，如 "AI 新闻"、"OpenAI 发布"
    
    Returns:
        JSON 格式的搜索结果列表
    """
    # 动手实验: 替换为真实搜索 API
    # from tavily import TavilyClient
    # client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    # return client.search(query)
    
    import json
    
    # 简单关键词匹配
    results = MOCK_NEWS_DB.get("default", [])
    for keyword, news_list in MOCK_NEWS_DB.items():
        if keyword != "default" and keyword.lower() in query.lower():
            results = news_list
            break
    
    formatted = []
    for i, item in enumerate(results, 1):
        formatted.append(
            f"{i}. [{item['title']}]({item['url']})\n"
            f"   {item['snippet']}"
        )
    
    return "搜索结果:\n" + "\n\n".join(formatted)


# -----------------------------------------------------------
# 工具 2: 抓取网页内容
# -----------------------------------------------------------

@tool
def fetch_page(url: str) -> str:
    """抓取指定网页的详细内容。
    
    Args:
        url: 网页 URL
    
    Returns:
        网页正文内容
    """
    # 动手实验: 替换为真实网页抓取
    # import requests
    # from bs4 import BeautifulSoup
    # response = requests.get(url, timeout=10)
    # soup = BeautifulSoup(response.text, 'html.parser')
    # return soup.get_text()
    
    if url in MOCK_PAGE_CONTENT:
        return f"网页内容 ({url}):\n{MOCK_PAGE_CONTENT[url]}"
    
    # 模拟: 尝试部分匹配
    for known_url, content in MOCK_PAGE_CONTENT.items():
        if known_url in url or url in known_url:
            return f"网页内容 ({known_url}):\n{content}"
    
    return f"无法抓取 {url}: 网页不存在或无法访问 (Mock 数据中无此页面)"


# -----------------------------------------------------------
# 测试
# -----------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("测试 web_search")
    print("=" * 60)
    result = web_search.invoke({"query": "AI 新闻"})
    print(result)
    
    print("\n" + "=" * 60)
    print("测试 fetch_page")
    print("=" * 60)
    result2 = fetch_page.invoke({"url": "https://example.com/gpt5-announcement"})
    print(result2[:500])

"""
============================================================
动手实验建议:
1. 注册 Tavily API (免费额度 1000次/月)，替换 web_search 的 mock 实现
2. 用 requests + BeautifulSoup 实现真实的 fetch_page
3. 添加 search_news_by_date(query, date) 工具，支持按日期过滤
4. 给 web_search 添加分页参数 (page, page_size)
5. 单元测试: 写 pytest 测试覆盖 mock 数据的各种搜索关键词
============================================================
"""
