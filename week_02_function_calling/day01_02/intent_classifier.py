"""
第2周 Day 1-2：意图识别器（Week 1 移动到 Week 2 作为前置铺垫）
=============================================================
目标：写一个"意图分类器"——这是 Agent 理解用户需求的第一步

实际应用场景：
  在 Agent 系统中，意图分类用于决定：
  - 调用哪个工具？
  - 走哪条处理流程？
  - 是否需要先追问澄清？

Java 类比：
  这等价于你在后端写的一个请求路由器（Router/Dispatcher）。
  先解析请求意图，再分发到对应的 Handler。

Run: python week_02_function_calling/day01_02/intent_classifier.py
"""
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

# 意图分类的系统提示词——这是 prompt engineering 的核心
SYSTEM_PROMPT = """你是意图分类器。分析用户输入，返回 JSON：

{
  "intent": "query" | "command" | "chat",
  "entities": ["提取的关键实体列表"],
  "confidence": 0.0 到 1.0 之间的置信度
}

分类标准：
- query: 用户想获取信息（如"今天天气怎么样"、"解释闭包"）
- command: 用户想执行操作（如"创建一个文件"、"发送邮件给张三"）
- chat: 闲聊或问候（如"你好"、"今天心情不错"）

只输出 JSON，不要其他任何内容。"""


def classify_intent(user_input: str) -> dict:
    """
    对用户输入进行意图分类。
    
    参数:
        user_input: 用户原始输入文本
    返回:
        dict 包含 intent、entities、confidence
    """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_input}
        ],
        response_format={"type": "json_object"},
        temperature=0.0  # 分类任务，确定性最重要
    )
    
    # ---- Python 语法提示 ----
    # json.loads() = Java 的 new ObjectMapper().readValue(jsonStr, Map.class)
    return json.loads(response.choices[0].message.content)


# 测试各种输入
test_inputs = [
    "今天杭州天气怎么样？",
    "帮我创建一个名为 notes.txt 的文件",
    "你好啊！最近怎么样？",
    "Python 的装饰器和 Java 的注解有什么区别？",
    "把这段代码提交到 Git 仓库",
]

print("意图分类器测试")
print("=" * 60)
for user_input in test_inputs:
    result = classify_intent(user_input)
    intent = result.get("intent", "unknown")
    confidence = result.get("confidence", 0)
    entities = result.get("entities", [])
    
    # 根据意图选择不同的处理方式（模拟 Agent 路由）
    # ---- Python 语法提示 ----
    # match-case = Java 的 switch / Swift 的 switch
    # 注意：match-case 需要 Python 3.10+，3.9 请用 if/elif
    match intent:
        case "query":
            action = "→ 调用搜索/查询模块"
        case "command":
            action = "→ 调用命令执行模块"
        case "chat":
            action = "→ 调用闲聊模块"
        case _:
            action = "→ 默认处理"
    
    print(f"\n输入: {user_input}")
    print(f"  意图: {intent} (置信度: {confidence:.2f}) {action}")
    if entities:
        print(f"  实体: {entities}")

# ---- 动手实验 ----
# 1. 添加第 4 种意图："clarification"（用户信息不足，需要追问）
# 2. 修改 SYSTEM_PROMPT，让模型识别更多实体类型
# 3. 尝试用中文写 SYSTEM_PROMPT（模型对中英文 prompt 都有效果）
