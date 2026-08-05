"""
第2周 Day 1-2：Tool Schema 定义
================================
目标：理解 Function Calling 的 JSON Schema 定义

核心概念：
  Tool Schema = 函数签名的 JSON 描述。模型不执行函数，它只是"请求"你执行。
  你作为开发者，定义工具的描述和参数 schema，模型决定是否调用、传什么参数。

Java 类比：
  Tool Schema 等价于 Swagger/OpenAPI 的 @ApiOperation + @ApiParam 注解。
  它描述了 API 的接口契约，但实际的执行逻辑由你编写。

Run: python week_02_function_calling/day01_02/tool_schema.py
"""
import json

# ============================================================
# 定义一个工具的 JSON Schema
# ============================================================
# 这个定义告诉模型：
# - 有一个叫 get_weather 的函数
# - 接收一个 location 参数（字符串，必填）
# - 返回城市天气信息

WEATHER_TOOL = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "获取指定城市的实时天气信息，包括温度、湿度、天气状况",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "城市名称，如 'Beijing', 'Shanghai'"
                }
            },
            "required": ["location"]
        }
    }
}

# ============================================================
# 定义一个工具的 JSON Schema
# ============================================================
# 这个定义告诉模型：
# - 有一个叫 search_internet 的函数
# - 接收一个 location 参数（字符串，必填）
# - 返回网络搜索的信息

SEARCH_INTERNET = {
    "type": "function",
    "function": {
        "name": "search_internet",
        "description": "检索网络信息",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "搜索关键字"
                }
            },
            "required": ["keyword"]
        }
    }
}

# ============================================================
# 第二个工具：计算器
# ============================================================
CALCULATOR_TOOL = {
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "计算数学表达式，支持 +、-、*、/、**（幂运算）",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "数学表达式，如 '2 + 3 * 4'"
                }
            },
            "required": ["expression"]
        }
    }
}

# ============================================================
# 工具的实际实现
# ============================================================
def get_weather(location: str) -> str:
    """模拟天气查询（实际项目中这会调用真实 API）"""
    # 模拟数据——实际项目中替换为真实 API 调用
    weather_data = {
        "beijing": "晴，25°C，湿度 40%",
        "shanghai": "多云，28°C，湿度 65%",
        "hangzhou": "小雨，22°C，湿度 80%",
    }
    city = location.lower().replace("市", "")
    return weather_data.get(city, f"未找到 {location} 的天气数据")


def calculate(expression: str) -> str:
    """安全地计算数学表达式"""
    try:
        # ⚠️ eval 有安全风险！仅用于学习演示。
        # 生产环境应使用 ast.literal_eval 或专门的表达式解析器
        allowed_chars = set("0123456789+-*/().% ")
        if not all(c in allowed_chars for c in expression):
            return "错误：表达式包含不允许的字符"
        result = eval(expression)
        return f"计算结果: {result}"
    except Exception as e:
        return f"计算错误: {e}"

def search_internet(keyword: str) -> str:
    """模拟网络搜索（实际项目中这会调用真实 API）"""
    # 模拟数据——实际项目中替换为真实 API 调用
    search_data = {
        "beijing": "北京是中国的首都",
        "shanghai": "上海是中国的经济中心",
        "hangzhou": "杭州是浙江省的省会",
        "Elon Musk birth date": "1971-06-28",
        "埃隆·马斯克 出生年份": "1971年6月28日",
    }
    return search_data.get(keyword, f"未找到 {keyword} 的搜索结果")

# ---- 工具注册表（字典分发模式 = Java 的策略模式）----
TOOL_MAP = {
    "get_weather": get_weather,
    "calculate": calculate,
    "search_internet": search_internet
}

# 所有工具定义的列表
TOOLS = [WEATHER_TOOL, CALCULATOR_TOOL,SEARCH_INTERNET]

if __name__ == "__main__":
    print("工具 Schema 定义完成！")
    print(f"\n已注册工具:")
    for tool in TOOLS:
        name = tool["function"]["name"]
        desc = tool["function"]["description"]
        params = list(tool["function"]["parameters"]["properties"].keys())
        print(f"  - {name}({', '.join(params)}): {desc}")
    print(f"\n工具映射表: {list(TOOL_MAP.keys())}")
