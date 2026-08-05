"""
=============================================================================
文件: langsmith_trace.py
目标: LangSmith 追踪配置 — Agent 的可观测性基础
学习方式: 配置 LangSmith 环境变量，运行 Agent 后在 Web UI 查看完整追踪链
=============================================================================

类比提示:
- Java: LangSmith ≈ Spring Boot Actuator + Micrometer Tracing — 分布式追踪
        trace ≈ 一个完整的请求链路 (类似 Jaeger/Zipkin 的 span)
- JS:   LangSmith ≈ OpenTelemetry + Datadog — 前端到后端的全链路追踪
- 核心价值: 当 Agent 调用链变复杂时 (多节点、多工具、多轮)，追踪帮你定位问题
"""

import os
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.messages import HumanMessage

# ============================================================
# Python 语法提示:
# 环境变量配置 ≈ Java: -Dlangsmith.api_key=xxx (JVM 参数)
#                ≈ JS:   process.env.LANGCHAIN_API_KEY = "xxx"
# ============================================================

# -----------------------------------------------------------
# 1. LangSmith 配置
#    Java 类比: @Configuration class LangSmithConfig { ... }
#    JS 类比:   // .env 文件
# -----------------------------------------------------------

def configure_langsmith():
    """配置 LangSmith 追踪。
    
    前提: 在 https://smith.langchain.com 注册并获取 API Key
    
    环境变量说明:
    - LANGCHAIN_TRACING_V2=true    启用追踪 v2
    - LANGCHAIN_API_KEY=ls__...    你的 API Key
    - LANGCHAIN_PROJECT=xxx        项目名 (在 LangSmith UI 中分类)
    - LANGCHAIN_ENDPOINT=...       (可选) 自托管 LangSmith 地址
    """
    config = {
        "LANGCHAIN_TRACING_V2": "true",
        "LANGCHAIN_API_KEY": os.getenv("LANGCHAIN_API_KEY", "ls__your_key_here"),
        "LANGCHAIN_PROJECT": "agent-learning-labs",
        "LANGCHAIN_ENDPOINT": "https://api.smith.langchain.com",
    }
    
    for key, value in config.items():
        os.environ[key] = value
        masked = value[:15] + "..." if len(value) > 15 else value
        print(f"  {key}={masked}")
    
    return all(v != "" and "your_key" not in v for k, v in config.items())


# -----------------------------------------------------------
# 2. 带追踪的 Agent 演示
# -----------------------------------------------------------

@tool
def get_weather(location: str) -> str:
    """查询天气。追踪会自动记录每次工具调用的输入/输出。"""
    db = {"北京": "28°C", "上海": "31°C"}
    return db.get(location, "无数据")


def run_traced_agent():
    """运行一个简单的 Agent，追踪会在 LangSmith 中生成完整的 trace。
    
    在 LangSmith UI 中可以看到:
    1. 总览: 延迟、token 用量、成本
    2. LLM 调用: prompt、completion、token 数
    3. 工具调用: 输入参数、返回值
    4. 调用链: 哪个节点调用了哪个工具，顺序如何
    """
    from langchain.agents import create_tool_calling_agent, AgentExecutor
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    tools = [get_weather]
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是有用的助手。"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    
    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, verbose=False)
    
    # 每次 invoke 生成一个 trace
    result = executor.invoke({"input": "北京天气怎么样？用中文回答"})
    print(f"结果: {result['output']}")
    
    print("\n查看追踪: https://smith.langchain.com")
    print(f"项目: agent-learning-labs")


# -----------------------------------------------------------
# 3. 自定义追踪 (高级)
# -----------------------------------------------------------

def demonstrate_custom_tracing():
    """演示如何在 LangSmith 追踪中添加自定义元数据。
    
    Java 类比: @SpanTag(key="user_id", value="123")
    JS 类比:   span.setAttribute("user_id", "123")
    """
    from langsmith import traceable
    
    @traceable(
        run_type="tool",  # 标记为工具类型
        metadata={"version": "1.0.0", "environment": "dev"},
    )
    def custom_search(query: str) -> str:
        """自定义搜索函数，每次调用都会在 LangSmith 中生成 span。"""
        # 真实场景: 调用搜索 API
        return f"搜索结果: {query}"
    
    # 调用
    result = custom_search("AI Agent trends")
    print(f"自定义追踪结果: {result}")


# -----------------------------------------------------------
# 4. 主入口
# -----------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("LangSmith 追踪配置")
    print("=" * 60)
    
    is_configured = configure_langsmith()
    
    if is_configured:
        print("\n✓ LangSmith 已配置，运行 Agent...")
        run_traced_agent()
        demonstrate_custom_tracing()
    else:
        print("\n✗ LangSmith 未配置。请设置环境变量:")
        print("  export LANGCHAIN_API_KEY=ls__...")
        print("  export LANGCHAIN_TRACING_V2=true")
        print("  export LANGCHAIN_PROJECT=agent-learning-labs")

"""
============================================================
动手实验建议:
1. 注册 LangSmith 账号 (免费)，获取 API Key 并配置
2. 运行 basic_graph.py，在 LangSmith UI 查看完整的图执行链路
3. 对比不同 Agent 范式的追踪差异: ReAct vs Plan-Execute
4. 在追踪中添加自定义 metadata (如 user_id, session_id)
5. 用 LangSmith 的 "Add to Dataset" 功能收集测试用例
============================================================
"""
