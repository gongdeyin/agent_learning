"""
=============================================================================
文件: langchain_quickstart.py
目标: 用 LangChain 高级 API 快速复现第2周的手写 ReAct Agent
学习方式: 先理解第2周手写 ReAct 循环的每个步骤，再看 LangChain 如何用三行代码替代
=============================================================================

类比提示:
- Java: LangChain 的 AgentExecutor ≈ Spring 的 DispatcherServlet，自动调度请求
- JS:   create_tool_calling_agent ≈ async middleware chain，自动处理 tool calling 循环
- 手写 ReAct 循环 ≈ 手动写 while loop + if/else 判断 Thought/Action/Observation
- LangChain 封装 ≈ 框架帮你跑这个 while loop，你只需定义 tools + prompt
"""

# ============================================================
# Python 语法提示:
# @tool 装饰器 ≈ Java 的 @Component 注解 ≈ JS 的 decorator 模式
# 它会把普通函数包装成 LangChain 能识别的 Tool 对象
# ============================================================

from langchain_core.runnables.base import Runnable
import os
from pyexpat import model
from typing import Any
from unittest import result
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# -----------------------------------------------------------
# 1. 定义工具 — 用 @tool 装饰器
#    Java 类比: @Component public class WeatherTool { ... }
#    JS 类比:   const getWeather = tool(async (location) => { ... })
# -----------------------------------------------------------

@tool
def get_weather(location: str) -> str:
    """查询指定城市的实时天气信息。
    
    Args:
        location: 城市名称，如 "北京"、"上海"
    
    Returns:
        天气描述字符串
    """
    # 动手实验: 替换为真实的天气 API 调用 (如 OpenWeatherMap)
    weather_db = {
        "北京": "晴天，28°C，湿度45%，微风",
        "上海": "多云转晴，31°C，湿度60%，东南风3级",
        "深圳": "雷阵雨，26°C，湿度85%，西南风4级",
    }
    return weather_db.get(location, f"未找到 {location} 的天气数据，请确认城市名称")


@tool
def calculate(expression: str) -> str:
    """执行数学计算。支持 +、-、*、/、** 等运算。
    
    Args:
        expression: 数学表达式字符串，如 "3.14 * 25"
    
    Returns:
        计算结果字符串
    """
    try:
        # 危险: eval 在生产环境不安全！这里仅用于学习
        # Java 类比: ScriptEngine.eval() / JS 类比: eval()
        result = eval(expression, {"__builtins__": {}}, {})
        return f"计算结果: {expression} = {result}"
    except Exception as e:
        return f"计算出错: {str(e)}"


# -----------------------------------------------------------
# 2. 定义 LLM
#    Java 类比: ChatOpenAI ≈ 一个 HTTP Client 封装，调用 LLM API
#    JS 类比:   new OpenAI({ model: "..." })
#    课程默认演示 OpenAI；若没有真实 OPENAI_API_KEY，会自动回退到
#    .env 里的 DEEPSEEK_API_KEY (DeepSeek 兼容 OpenAI 协议)，方便直接运行。
# -----------------------------------------------------------

@tool
def get_weather(location: str) -> str:
    """查询指定城市的实时天气信息。
    
    Args:
        location: 城市名称，如 "北京"、"上海"
    
    Returns:
        天气描述字符串
    """
    # 动手实验: 替换为真实的天气 API 调用 (如 OpenWeatherMap)
    weather_db = {
        "北京": "晴天，28°C，湿度45%，微风",
        "上海": "多云转晴，31°C，湿度60%，东南风3级",
        "深圳": "雷阵雨，26°C，湿度85%，西南风4级",
    }
    return weather_db.get(location, f"未找到 {location} 的天气数据，请确认城市名称")

@tool
def calculate(expression: str) -> str:
    """执行数学计算。支持 +、-、*、/、** 等运算。
    
    Args:
        expression: 数学表达式字符串，如 "3.14 * 25"
    
    Returns:
        计算结果字符串
    """
    try:
        # 危险: eval 在生产环境不安全！这里仅用于学习
        # Java 类比: ScriptEngine.eval() / JS 类比: eval()
        result = eval(expression, {"__builtins__": {}}, {})
        return f"计算结果: {expression} = {result}"
    except Exception as e:
        return f"计算出错: {str(e)}"

load_dotenv()  # 从项目根目录的 .env 加载环境变量

def build_llm():
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url=os.getenv("DEEPSEEK_BASE_URL")
    model = os.getenv("DEEPSEEK_MODEL")
    
    return ChatOpenAI(
        api_key=api_key,
        base_url=base_url,
        model=model,
        temperature=0.1
    )

llm=build_llm()

# -----------------------------------------------------------
# 3. 组织工具列表
#    Java 类比: List<Tool> tools = Arrays.asList(weatherTool, calcTool);
#    JS 类比:   const tools = [getWeather, calculate];
# -----------------------------------------------------------
tools=[get_weather,calculate]

# -----------------------------------------------------------
# 4. 定义 Prompt 模板
#    对比手写 ReAct: 之前你手动拼接 "Thought: ... Action: ..."，现在用模板
#    Java 类比: MessageFormat 或 StringBuilder 拼接
# -----------------------------------------------------------

prompt=ChatPromptTemplate.from_messages([
    ("system","你是一个有用的助手。你可以使用工具来获取信息和执行计算。"),
    ("human","{input}"),
    MessagesPlaceholder("agent_scratchpad"),
])

# -----------------------------------------------------------
# 5. 创建 Agent — 这是关键！
#    create_tool_calling_agent 自动帮你:
#    (a) 把工具定义注入 prompt (让 LLM 知道有哪些函数可调用)
#    (b) 解析 LLM 输出的 function call (把 tool_calls 反序列化成结构化调用)
#    注意: (c) "执行工具 + 把结果反馈给 LLM" 这一步是由下面的 AgentExecutor
#          在循环里做的，不是 create_tool_calling_agent 本身。
#    手写版 (week-02 react_loop.py) 你需要自己写循环做这三件事，这里拆成两步。
# -----------------------------------------------------------
agent: Runnable[Any, Any]=create_tool_calling_agent(llm,tools,prompt)

excutor=AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    max_iterations=10,
    handle_parsing_errors=True,
)

if __name__ == "__main__":
    input="北京的天气怎么样？"
    print("=" * 60)
    print("测试 1: 天气查询")
    print("=" * 60)

    excutor.invoke({"input":input})

    # === 需要多步推理的查询 ===
    print("\n" + "=" * 60)
    print("测试 2: 多步推理 (计算 + 天气)")
    print("=" * 60)

    input = "北京的温度（28°C）换算成华氏度是多少？同时查一下深圳的天气"
    excutor.invoke({"input":input})









