"""
第2周 Day 5-7：MCP 协议入门（P1 补强）
======================================
MCP = Model Context Protocol（模型上下文协议）
目标：理解 Agent 工具调用的"现代标准" —— 为什么需要它、协议怎么运转。

一句话总结：
  Function Calling 是"模型 ↔ 单个服务"的内部协议（本机私有）
  MCP 是"Agent ↔ 任意工具/数据源"的开放标准协议（像 USB-C 一样通用）

类比提示：
  - Java:   Function Calling ≈ 直接调用自己项目里的 Service 方法
            MCP ≈ 通过 JDBC/REST 标准协议调用"任何数据库"
  - JS:     MCP 之于 Agent 工具 ≈ HTTP 之于 Web 服务（统一的传输标准）
  - iOS:    MCP ≈ 系统里的 Intent/Extension（App 之间通过标准协议协作）

为什么要有 MCP？
  问题：每接一个工具（数据库、浏览器、GitHub、文件系统...）都要写专属 adapter
  解决：MCP 定义统一协议 —— 工具提供方实现一次 MCP Server，
        所有 Agent/客户端都能即插即用。

本文件 3 个实验：
  Part 1: MCP 协议解剖 — 看懂一次完整的 JSON-RPC 交互
  Part 2: 最小 MCP Server — 用纯标准库实现（不依赖外部包，可直接运行）
  Part 3: 官方 SDK 写法 — 生产环境的标准代码（需 pip install mcp）

Run: python week_02_function_calling/day05_07/mcp_intro.py
"""
import json


# ============================================================
# Part 1: MCP 协议解剖
# ============================================================

def part1_protocol_anatomy():
    """讲解 MCP 的核心协议流程（JSON-RPC 2.0）。"""
    print("=" * 66)
    print("Part 1: MCP 协议解剖")
    print("=" * 66)

    print("""
MCP 基于 JSON-RPC 2.0（类比：Web 服务基于 HTTP）。
一条 MCP 消息就是一个 JSON 对象:

  {
    "jsonrpc": "2.0",     ← 协议版本（固定）
    "id": 1,              ← 请求编号（类似 HTTP 请求的 correlation id）
    "method": "tools/call", ← 方法名（类似 REST 的 /api/tools/call）
    "params": {...}         ← 参数（类似请求体）
  }

一次标准会话的三步握手:
┌────────┐                     ┌──────────────┐
│ Client │                     │  MCP Server  │
│ (Agent)│                     │  (工具提供方) │
└───┬────┘                     └──────┬───────┘
    │  1. initialize (打招呼)         │
    │────────────────────────────────→│
    │   ← 2. 返回协议版本/能力列表     │
    │←────────────────────────────────│
    │  3. tools/list (问: 你有什么工具) │
    │────────────────────────────────→│
    │   ← 4. 返回工具清单 (名称/描述/参数)│
    │←────────────────────────────────│
    │  5. tools/call (调用某个工具)     │
    │────────────────────────────────→│
    │   ← 6. 返回工具执行结果           │
    │←────────────────────────────────│
    
类比：
  - initialize ≈ HTTP 的 TLS 握手 / 登录鉴权
  - tools/list ≈ 服务的 OpenAPI schema / WSDL（自我描述）
  - tools/call ≈ 真正的 HTTP 业务请求
""")

    # 展示一个真实的 tools/list 响应
    print("示例：MCP Server 返回的 tools/list 响应")
    print(json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "tools": [
                {
                    "name": "get_weather",
                    "description": "查询城市天气",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "city": {"type": "string", "description": "城市名"}
                        },
                        "required": ["city"]
                    }
                }
            ]
        }
    }, ensure_ascii=False, indent=2))
    print("""
→ 注意：inputSchema 就是 OpenAI Function Calling 的 tools 参数！
   week_02/day01_02/tool_schema.py 里写的 TOOLS，本质就是 MCP 的 tools/list 内容。
   所以你已经会写 MCP 的一半了。
""")


# ============================================================
# Part 2: 最小 MCP Server — 纯标准库实现（可直接运行）
# ============================================================

# ---- 模拟的工具实现（就是 week_02 里那几个工具）----
TOOL_IMPLEMENTATIONS = {
    "get_weather": lambda city: f"{city}：晴天，25°C，东北风 3 级",
    "calculate": lambda expr: f"{expr} = {eval(expr)}",  # 演示用，生产禁止 eval
    "get_time": lambda: "2026-08-07 10:00:00 (Asia/Shanghai)",
}

# ---- 工具元数据（等价于 MCP 的 tools/list 返回内容）----
TOOL_METADATA = [
    {
        "name": name,
        "description": f"工具: {name}",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    }
    for name in TOOL_IMPLEMENTATIONS
]


def handle_rpc_request(message: dict) -> dict:
    """
    一个极简 MCP Server 的核心调度器。
    输入一条 JSON-RPC 消息 → 返回对应响应。

    类比：Spring 的 @RestController + @RequestMapping，
    这里 method 字段就是 URL，params 就是请求体。
    """
    method = message.get("method")
    req_id = message.get("id")

    # ---- 1. initialize：协议握手 ----
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2025-06-18",  # 当前 MCP 协议版本
                "capabilities": {"tools": {}},     # 本服务支持工具能力
                "serverInfo": {"name": "mini-mcp-server", "version": "1.0.0"},
            },
        }

    # ---- 2. tools/list：暴露工具清单 ----
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOL_METADATA}}

    # ---- 3. tools/call：执行工具 ----
    if method == "tools/call":
        params = message.get("params", {})
        tool_name = params.get("name")
        args = params.get("arguments", {})
        try:
            result = TOOL_IMPLEMENTATIONS[tool_name](**args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": str(result)}]},
            }
        except KeyError:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"未知工具: {tool_name}"},
            }

    # ---- 4. 未知方法 ----
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"方法未实现: {method}"},
    }


def part2_mini_mcp_server():
    """用标准库模拟一次完整的 MCP 客户端 ↔ 服务器会话。"""
    print("\n" + "=" * 66)
    print("Part 2: 最小 MCP Server（纯标准库，模拟完整会话）")
    print("=" * 66)

    # 模拟"网络传输"：客户端发消息 → 服务器处理 → 返回响应
    def send_and_receive(request: dict) -> dict:
        print(f"\n  Client → Server: {json.dumps(request, ensure_ascii=False)[:90]}...")
        response = handle_rpc_request(request)
        print(f"  Server → Client: {json.dumps(response, ensure_ascii=False)[:90]}...")
        return response

    print("\n[会话开始] 客户端连接 MCP Server...")

    # 第 1 步：握手
    send_and_receive({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}})

    # 第 2 步：发现工具
    tools_resp = send_and_receive({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
    print(f"\n  → Agent 发现可用工具: {tool_names}")

    # 第 3 步：调用工具（Agent 决定调用 get_weather）
    send_and_receive({
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "get_weather", "arguments": {"city": "北京"}},
    })

    print("""
  → 注意：这个最小实现就是 MCP 协议的核心！
    生产环境的 mcp SDK 只是在外面包了一层：
    - 传输层（stdio / HTTP / SSE）
    - 鉴权、错误处理、流式响应
    - 更多能力（resources / prompts / sampling）""")


# ============================================================
# Part 3: 官方 SDK 写法（生产环境）
# ============================================================

def part3_official_sdk():
    """展示 MCP Python SDK 的标准写法（需 pip install mcp）。"""
    print("\n" + "=" * 66)
    print("Part 3: 官方 SDK 写法（生产环境）")
    print("=" * 66)

    try:
        import mcp
        print(f"  mcp SDK 已安装 (版本 {mcp.__version__})，可直接运行完整示例！")
        print("  → 请查看 mcp_intro_sdk.py 文件了解完整实现。")
        print("  → 或运行: python week_02_function_calling/day05_07/mcp_intro_sdk.py")
    except ImportError:
        print("""
  mcp SDK 未安装。生产环境的标准写法如下（核心 3 步）:

  # ---- Server 端（工具提供方）----
  # pip install mcp
  from mcp.server.fastmcp import FastMCP

  mcp = FastMCP("my-tools")

  @mcp.tool()   # 一行装饰器就把普通函数变成 MCP 工具
  def get_weather(city: str) -> str:
      \"\"\"查询城市天气\"\"\"
      return f"{city}：晴天，25°C"

  if __name__ == "__main__":
      mcp.run()   # 默认走 stdio 传输（类比：命令行管道）

  # ---- Client 端（Agent 侧）----
  from mcp import ClientSession, StdioServerParameters
  from mcp.client.stdio import stdio_client

  async def connect():
      params = StdioServerParameters(command="python", args=["server.py"])
      async with stdio_client(params) as (read, write):
          async with ClientSession(read, write) as session:
              await session.initialize()
              tools = await session.list_tools()   # → tools/list
              result = await session.call_tool("get_weather", {"city": "北京"})
              print(result)                          # → tools/call

  # 安装后运行: python week_02_function_calling/day05_07/mcp_intro_sdk.py
        """)


if __name__ == "__main__":
    part1_protocol_anatomy()
    part2_mini_mcp_server()
    part3_official_sdk()

    print("\n" + "=" * 66)
    print("小结：MCP 核心 3 步")
    print("=" * 66)
    print("""
  1. initialize   — 握手，约定协议版本
  2. tools/list   — 工具自我描述（= 你已会的 TOOLS schema）
  3. tools/call   — 执行工具并返回结果

  与前面课程的联系:
    week_02 function calling → 本机协议，MCP 是其标准化/通用化
    week_06 multi-agent      → Agent 之间也可以通过 MCP 共享工具
    LangChain 生态           → langchain-mcp-adapters 把 MCP 工具转成 LangChain Tool
    """)


# ---- 动手实验（Modify & Break）----
# 1. 在 TOOL_IMPLEMENTATIONS 里加一个新工具，重新运行看 tools/list 变化
# 2. 调用一个不存在的工具 → 观察 -32601 错误码返回
# 3. 去掉 initialize 握手直接调用 tools/list → 思考：真实 MCP 会怎样？
# 4. 安装 mcp SDK 后运行 mcp_intro_sdk.py → 体验一行装饰器注册工具
# 5. 探索: 把 Part 2 的 stdio 传输改成 HTTP（类比: 本地调用 → 远程服务）
