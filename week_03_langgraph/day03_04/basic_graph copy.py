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
from audioop import add
from multiprocessing import context
from unicodedata import name

from langchain_community.tools.ddg_search.tool import DuckDuckGoSearchResults
import os
import re
import json
import ssl
from langchain_core.messages.tool import tool_call
from pydantic import config
import requests
from typing import Literal
from dotenv import load_dotenv
from langchain_deepseek import ChatDeepSeek
from langchain.tools import tool
from langchain_community.tools import DuckDuckGoSearchResults
from langchain_core.messages import HumanMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, END
from week_03_langgraph.day03_04.agent_state import AgentState 

# Monkey-patch: 修复 macOS LibreSSL 不支持 TLSv1.3 的问题
# ddgs 库硬编码了 minimum_version = TLSv1_3，但 Xcode 自带的 LibreSSL 2.8.3 不支持
import ddgs.http_client2

def patched_get_random_ssl_context(verify):
    import random
    commands = []
    # 用 TLSv1.2 替代 TLSv1.3（LibreSSL 2.8.3 支持的最高版本）
    commands.append(lambda context: setattr(context, "minimum_version", ssl.TLSVersion.TLSv1_2))
    commands.append(lambda context: setattr(context, "check_hostname", True))
    commands.append(lambda context: setattr(context, "verify_mode", ssl.CERT_REQUIRED))
    if verify is False:
        commands.append(lambda context: setattr(context, "check_hostname", False))
        commands.append(lambda context: setattr(context, "verify_mode", ssl.CERT_NONE))
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    random_command = random.choice(commands)
    random_command(ssl_context)
    return ssl_context

# ddgs.http_client2._get_random_ssl_context = patched_get_random_ssl_context

 # 复用前一天定义的状态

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


def pathch_get_random_ssl_content2(verify:bool):
    import random
    commands=[]
    commands.append(lambda context: setattr(context,"minimum_version",ssl.TLSVersion.TLSv1_2))
    commands.append(lambda context: setattr(context,"check_hostname",True))
    commands.append(lambda context: setattr(context,"verify_mode",ssl.CERT_REQUIRED if verify else ssl.CERT_NONE))

    if verify is False:
        commands.append(lambda context:setattr(context,"check_hostname",False))
        commands.append(lambda context:setattr(context,"verify_mode",ssl.CERT_NONE))
    ssl_context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    rendom_command=random.choice(commands)
    rendom_command(ssl_context)
    return ssl_context

ddgs.http_client2._get_random_ssl_context=pathch_get_random_ssl_content2

@tool
def get_weather(location: str) -> str:
    """查询指定城市的实时天气信息（数据来源：Open-Meteo 免费 API）。"""
    # 第一步：通过城市名查经纬度
    geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1&language=zh"
    geo_resp = requests.get(geo_url, timeout=10).json()
    if not geo_resp.get("results"):
        return f"未找到城市: {location}"
    lat = geo_resp["results"][0]["latitude"]
    lon = geo_resp["results"][0]["longitude"]
    city_name = geo_resp["results"][0].get("name", location)

    # 第二步：根据经纬度查实时天气
    weather_url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}&current_weather=true"
    )
    weather_resp = requests.get(weather_url, timeout=10).json()
    cw = weather_resp["current_weather"]
    temp = cw["temperature"]
    wind = cw["windspeed"]
    code = cw["weathercode"]

    # WMO 天气代码 → 中文描述
    wmo_desc = {
        0: "晴天", 1: "大部晴", 2: "多云", 3: "阴天",
        45: "有雾", 48: "雾凇", 51: "小毛毛雨", 53: "毛毛雨",
        55: "大毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
        71: "小雪", 73: "中雪", 75: "大雪",
        80: "阵雨", 81: "中等阵雨", 82: "强阵雨",
        95: "雷暴", 96: "冰雹雷暴", 99: "强冰雹雷暴",
    }
    desc = wmo_desc.get(code, f"天气代码{code}")

    return f"{city_name}: {desc}，{temp}°C，风速 {wind}km/h"


@tool
def calculate(expression: str) -> str:
    """执行数学计算。"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算出错: {e}"
from datetime import datetime
import pytz

@tool
def get_current_time(timezone: str = "Asia/Shanghai") -> str:
    """获取指定时区的当前准确日期和时间（基于系统时钟）。
    
    Args:
        timezone: 时区名称，如 'Asia/Shanghai', 'America/New_York', 'Europe/London', 'Asia/Tokyo', 默认为 Asia/Shanghai
    """
    day_of_week = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    try:
        tz = pytz.timezone(timezone)
        now = datetime.now(tz)
        return (f"当前时间 ({timezone}): "
                f"{now.strftime('%Y年%m月%d日')} "
                f"{day_of_week[now.weekday()]} "
                f"{now.strftime('%H:%M:%S')}")
    except Exception:
        # 时区名称无效时降级为系统本地时间
        now = datetime.now()
        return (f"时区 '{timezone}' 无法识别，当前本地时间: "
                f"{now.strftime('%Y年%m月%d日')} "
                f"{day_of_week[now.weekday()]} "
                f"{now.strftime('%H:%M:%S')}")

load_dotenv()

# DuckDuckGoSearchResults: 返回带 URL 的搜索结果，免费，无需 API Key
search: DuckDuckGoSearchResults = DuckDuckGoSearchResults(num_results=5)

tools = [get_weather, calculate, search,get_current_time]
tools_by_name={t.name:t for t in tools}

llm=ChatDeepSeek(
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    api_base=os.getenv("DEEPSEEK_BASE_URL"),
    model = os.getenv("DEEPSEEK_MODEL"),
    streaming=True,                          # 流式输出
    extra_body={"thinking": {"type": "enabled"}},  # 开启 DeepSeek 思考链
    )

llm_with_tools=llm.bind_tools(tools)

# 系统提示词 — 告诉 LLM 它的角色和行为
SYSTEM_PROMPT = """你是一个智能助手。你可以使用以下工具完成任务：
- get_weather: 查询真实天气（数据来自 Open-Meteo 免费 API）
- calculate: 执行数学运算
- get_current_time: 获取当前准确时间（按需指定时区）
- duckduckgo_results_json: 搜索网络获取最新信息，每次最多执行2个链接搜索（DuckDuckGo 搜索引擎，返回 title/link/snippet）
用中文回答，回答要简洁准确,搜索关键信息，减少无用搜索，加快回答速度"""

# 手动工具执行节点 — 打印实时进度，展示搜索 URL
class BasicToolNode:
    def __init__(self, tools: list) -> None:
        self.tools_by_name = {tool.name: tool for tool in tools}

    def __call__(self, state: AgentState):
        messages = state["messages"]
        last_message = messages[-1]
        tool_messages = []
        for tool_call in last_message.tool_calls:
            tool = self.tools_by_name[tool_call["name"]]
            args = tool_call.get("args", {})

            # 即时打印进度，让用户知道正在干活
            arg_str = json.dumps(args, ensure_ascii=False)
            is_search = "search" in tool_call["name"].lower() or "duckduckgo" in tool_call["name"].lower()
            if is_search:
                query_text = args.get("query", str(args))
                print(f"   🔍 搜索中: {query_text}", flush=True)
            else:
                print(f"   ⚡ 执行中: {tool_call['name']}({arg_str})", flush=True)

            result = tool.invoke(args)

            # 提取搜索结果的 URL，展示搜索来源
            if is_search and isinstance(result, str):
                links = re.findall(r'link:\s*(https?://[^\s,]+)', result)
                for link in links:
                    print(f"      ↳ {link}", flush=True)

            tool_messages.append(
                ToolMessage(content=str(result) if not isinstance(result, str) else result,
                            tool_call_id=tool_call["id"])
            )
        return {"messages": tool_messages}


def call_model(state:AgentState)->dict:
    message=state["messages"]
    full_message=[SystemMessage(SYSTEM_PROMPT)] + list(message)
    response=llm_with_tools.invoke(full_message)
    return {"messages":[response]}


def should_continue(state:AgentState)->Literal["tools","end"]:
    message=state["messages"]
    last_message=message[-1]

    if hasattr(last_message,"tool_calls") and last_message.tool_calls:
        return "tools"   
    return "end"    
 
def build_graph():
    workflow=StateGraph(AgentState)
    workflow.add_node("agent",call_model)
    workflow.add_node("tools",BasicToolNode(tools))

    workflow.set_entry_point("agent")
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        path_map={
            "tools":"tools",
            "end":END,
            }
    )
    
    workflow.add_edge(start_key="tools",end_key="agent")
    return workflow.compile()

def run_stream_test(graph, title: str, query: str):
    """流式执行测试 — 逐 token 实时输出，展示 Agent 思考过程"""
    print("=" * 60)
    print(f"测试: {title}")
    print("=" * 60)
    print()

    seen_ids = set()       # 去重：只对 tool_call 消息使用（完整决策，不会拆 chunk）
    thinking = False       # 是否正在流式输出思考链
    reply_started = False  # 是否已打印过"🤖 回复:" 头（避免逐 token 重复）
    step = 0

    for msg, meta in graph.stream(
        {"messages": [HumanMessage(content=query)]},
        stream_mode="messages",
        config={"recursion_limit":100}
    ):
        node = meta.get("langgraph_node", "")
        msg_id = getattr(msg, "id", id(msg))

        # --- Agent 节点输出 ---
        if node == "agent":
            content = getattr(msg, "content", "") or ""
            tool_calls = getattr(msg, "tool_calls", None)

            # 提取 DeepSeek reasoning_content（ChatDeepSeek 专有字段，思考链）
            reasoning = ""
            additional = getattr(msg, "additional_kwargs", None) or {}
            reasoning = additional.get("reasoning_content", "")

            # 1) 思考链内容（DeepSeek reasoning）— 最先输出
            if reasoning:
                if not thinking:
                    print("🧠 思考链: ", end="", flush=True)
                    thinking = True
                print(reasoning, end="", flush=True)

            # 2) 工具调用 — 用 seen_ids 防止回放旧消息
            if tool_calls and msg_id not in seen_ids:
                actual = [tc for tc in tool_calls if tc.get("name")]
                if actual:
                    if thinking:
                        print()
                        thinking = False
                    step += 1
                    print(f"\n💭 [第{step}步] Agent 决定调用工具:")
                    for tc in actual:
                        print(f"   🔧 {tc['name']}({json.dumps(tc.get('args', {}), ensure_ascii=False)})")
                    print("   ⏳ 执行工具...")
                reply_started = False   # 新一轮对话，重置回复头

            # 3) 最终回复文本 — 只在首个 chunk 打印"🤖 回复:"头
            if content and not tool_calls:
                if thinking:
                    print()            # 思考链 → 回复 过渡换行
                    thinking = False
                if not reply_started:
                    print("🤖 回复: ", end="", flush=True)
                    reply_started = True
                print(content, end="", flush=True)

            # 仅对 tool_call 消息去重（完整决策，非流式 chunk）
            if tool_calls:
                seen_ids.add(msg_id)

        # --- 工具节点输出 ---
        elif node == "tools":
            if thinking:
                print()
                thinking = False
            content = getattr(msg, "content", "")
            name = getattr(msg, "name", "tool")

            # 截断太长的工具返回
            if len(content) > 500:
                preview = content[:200].replace("\n", " ") + "..."
            else:
                preview = content.replace("\n", " ")

            if preview:
                print(f"📋 [{name}] {preview}")

    if thinking:
        print()
    print("\n✅ 完成!\n")

def run_steam_test2(graph,title:str,query:str):
    thinking = False
    reply_started = False
    step = 0
    seen_ids=set()

    stream_step=0
    for msg,meta in graph.stream(
        {
            "messages":[HumanMessage(content=query)],
        },
        stream_mode="messages",
        config={"recursion_limit":100}
    ):
        node=meta.get("langgraph_node","")
        msg_id=getattr(msg,"id",id(msg))

        if node=="agent":
            content = getattr(msg,"content","") or ""
            tool_calls=getattr(msg,"tool_calls",None)

            reasoning = ""
            additional = getattr(msg,"additional_kwargs",None) or {}
            reasoning = additional.get("reasoning_content", "")

            if reasoning:
                if not thinking:
                    print("🧠 思考中: ", end="", flush=True)
                    thinking = True
                print(reasoning, end="", flush=True)
            if  tool_calls and msg_id not in seen_ids:
                actual = [tc for tc in tool_calls if tc.get("name")]
                if actual:
                    if thinking:
                        print()
                        thinking = False
                    step += 1
                    print(f"\n [第{step}步] 工具调用:")
                    for tc in actual:
                        print(f" 🔧 {tc['name']}({json.dumps(tc.get('args', {}), ensure_ascii=False)})")
                    reply_started = False

            if content and not tool_calls:
                if thinking:
                    print()
                    thinking = False
                if not reply_started:
                    print("🤖 回复: ", end="", flush=True)
                    reply_started = True
                print(content, end="", flush=True)

            if tool_calls:
                seen_ids.add(msg_id)

        elif node=="tools":
            if thinking:
                print()
                thinking = False
            content = getattr(msg, "content", "")
            name = getattr(msg, "name", "tool")

            if len(content) > 500:
                preview = content[:500]
            else:
                preview = content
            if preview:
                print(f"📋 [{name}] {preview}")

    if thinking:
        print()
    print("\n✅ 完成!\n")   




if __name__ == "__main__":
    graph = build_graph()

    # 测试 1: 简单天气查询
    # run_stream_test(graph, "单次工具调用 (天气查询)", "北京天气怎么样？")

    # # 测试 2: 多步推理 (多次工具调用)
    # run_steam_test2(
    #     graph,
    #     "多步推理",
    #     "从网络搜索 北京,深圳,杭州的天气分别是多少？把深圳温度数字提取出来乘以2"
    # )

    # 测试 3: 复杂搜索 + 推理
    run_stream_test(
        graph,
        "网络搜索",
        "是否有移动端agent框架"
    )






   





