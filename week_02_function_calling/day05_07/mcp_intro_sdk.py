"""
第2周 Day 5-7：MCP 官方 SDK 完整示例（P1 补强）
==============================================
前置：先看 mcp_intro.py（协议解剖），再运行本文件。
依赖：pip install mcp

本文件演示:
  - Server 端: 用 FastMCP 一行装饰器注册 3 个工具
  - Client 端: 连接 Server → 握手 → 发现工具 → 调用工具

Run:
  方式 A（推荐，单进程内演示）:
      python week_02_function_calling/day05_07/mcp_intro_sdk.py
  方式 B（体验真实 stdio 传输，两个终端）:
      # 终端1 启动 Server:  python -m week_02_function_calling.day05_07.mcp_intro_sdk --server
      # 终端2 运行 Client:  python week_02_function_calling/day05_07/mcp_intro_sdk.py --client
"""
import sys

try:
    import asyncio
    from mcp.server.fastmcp import FastMCP
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    print("⚠️  未安装 mcp SDK，请先执行: pip install mcp")
    print("   安装后重新运行本文件。\n")
    print("=" * 60)
    print("【SDK 未安装时的完整代码参考】")
    print("（以下代码与运行时逻辑一致，可直接阅读学习）")
    print("=" * 60)


# ============================================================
# Server 端：工具提供方
# ============================================================

SERVER_CODE = '''
# server.py —— 工具提供方（类比：一个微服务）
from mcp.server.fastmcp import FastMCP

# 创建一个 MCP Server（名字就像服务的"应用名"）
mcp = FastMCP("weather-service")

@mcp.tool()  # 一行装饰器：普通函数 → MCP 工具
def get_weather(city: str) -> str:
    """查询城市天气"""  # docstring 自动变成工具的 description
    return f"{city}：晴天，25°C，东北风 3 级"

@mcp.tool()
def calculate(expr: str) -> str:
    """计算数学表达式（仅允许数字与运算符，禁止任意代码执行）"""
    import ast
    # 白名单：只放行数字常量和算术运算符节点，杜绝任意代码执行
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
    tree = ast.parse(expr, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError(f"不允许的表达式: {expr}")
    return f"{expr} = {eval(compile(tree, '<expr>', 'eval'), {'__builtins__': {}}, {})}"

@mcp.tool()
def get_time() -> str:
    """获取当前时间"""
    import datetime
    return str(datetime.datetime.now())

if __name__ == "__main__":
    mcp.run()  # 默认 stdio 传输
'''


def run_server():
    """启动 MCP Server（stdio 模式）。"""
    print("=" * 60)
    print("[Server] 启动 MCP Server: weather-service")
    print("[Server] 通过 stdio 传输，等待 Client 连接...")
    print("=" * 60)

    mcp = FastMCP("weather-service")

    @mcp.tool()
    def get_weather(city: str) -> str:
        """查询城市天气"""
        return f"{city}：晴天，25°C，东北风 3 级"

    @mcp.tool()
    def calculate(expr: str) -> str:
        """计算数学表达式（仅允许数字与运算符，禁止任意代码执行）"""
        import ast
        allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
                   ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
        tree = ast.parse(expr, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, allowed):
                raise ValueError(f"不允许的表达式: {expr}")
        return f"{expr} = {eval(compile(tree, '<expr>', 'eval'), {'__builtins__': {}}, {})}"

    @mcp.tool()
    def get_time() -> str:
        """获取当前时间"""
        import datetime
        return str(datetime.datetime.now())

    mcp.run()


# ============================================================
# Client 端：Agent 侧
# ============================================================

async def run_client():
    """连接 MCP Server → 握手 → 列工具 → 调工具。"""
    print("=" * 60)
    print("[Client] 连接 MCP Server (stdio)")
    print("=" * 60)

    # stdio 参数：用哪个命令启动 server 进程
    # 类比：Java 里 ProcessBuilder("python", "server.py") 启动子进程
    server_params = StdioServerParameters(
        command=sys.executable,  # 当前 python 解释器
        args=["week_02_function_calling/day05_07/mcp_intro_sdk.py", "--server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # 第 1 步：握手 initialize
            init = await session.initialize()
            print(f"\n[握手成功] Server: {init.serverInfo.name} "
                  f"(MCP 协议 {init.protocolVersion})")

            # 第 2 步：发现工具 tools/list
            tools = await session.list_tools()
            print(f"\n[发现工具] 共 {len(tools.tools)} 个:")
            for t in tools.tools:
                print(f"  - {t.name}: {t.description}")

            # 第 3 步：调用工具 tools/call
            print("\n[调用工具] get_weather(city='北京'):")
            result = await session.call_tool("get_weather", {"city": "北京"})
            for content in result.content:
                if content.type == "text":
                    print(f"  → {content.text}")

            print("\n[调用工具] calculate(expr='(2 + 3) * 4'):")
            result = await session.call_tool("calculate", {"expr": "(2 + 3) * 4"})
            for content in result.content:
                if content.type == "text":
                    print(f"  → {content.text}")

    print("\n[完成] 会话已关闭。")


if __name__ == "__main__":
    if "--server" in sys.argv:
        run_server()
    elif "--client" in sys.argv:
        if MCP_AVAILABLE:
            asyncio.run(run_client())
        else:
            print("\n请先安装 mcp SDK: pip install mcp")
    else:
        # 默认方式：直接展示（若无 SDK 则打印参考代码）
        if MCP_AVAILABLE:
            print("直接运行单进程 demo 需要 mcp.run() 阻塞，推荐方式：")
            print("  方式 B: 两个终端分别跑 --server 和 --client\n")
            print("  或者改用下面的顺序（本进程先展示原理）: ")
        print(SERVER_CODE)
        print("\n" + "=" * 60)
        print("运行方式：")
        print("  终端 1: python -m week_02_function_calling.day05_07.mcp_intro_sdk --server")
        print("  终端 2: python week_02_function_calling/day05_07/mcp_intro_sdk.py --client")
        print("=" * 60)

# ---- 动手实验（Modify & Break）----
# 1. 在 Server 里新增一个工具 → Client 的 tools/list 会自动发现
# 2. 把 stdio 换成 SSE 传输（mcp.server.sse）→ 体验远程服务
# 3. 用 langchain-mcp-adapters 把 MCP 工具接入 LangChain Agent
# 4. 思考: 你的 week_06 多 Agent 团队里，哪些工具适合做成 MCP Server？
