"""
第2周 Day 1-2：结构化输出（强制返回 JSON）（Week 1 移动到 Week 2 作为前置铺垫）
===============================================================================
目标：让模型返回结构化 JSON，而非自由文本

Java 类比：
  response_format={"type": "json_object"}
  ≈ 在 Spring Boot 的 Controller 上加 @ResponseBody + Jackson 自动序列化

为什么重要：
  Agent 需要解析模型的输出来做下一步决策。
  如果模型返回自由文本，你无法可靠地提取信息。
  强制 JSON 是 Agent 可编程性的基础——也是定义 Tool Schema 的前置知识。

Run: python week-02-function-calling/day01-02/structured_output.py
"""
import os
import json  # Python 的 JSON 库 = Java 的 Jackson / Gson
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

# ============================================================
# 例 1：简单 JSON 提取
# ============================================================
SYSTEM_EXTRACTOR = (
    "你是一个信息提取器。从用户文本中提取姓名、年龄、城市，"
    "以 JSON 格式返回。如果某项信息不存在，值设为 null。"
    '格式：{"name": "...", "age": ..., "city": "..."}'
)

user_input = "大家好我是张三，今年25岁，来自北京"

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": SYSTEM_EXTRACTOR},
        {"role": "user", "content": user_input}
    ],
    response_format={"type": "json_object"},  # 关键！强制 JSON
    temperature=0.0  # 结构化输出用低 temperature
)

# ---- Python 语法提示 ----
# json.loads() = Java 的 new Gson().fromJson(jsonStr, Map.class)
result = json.loads(response.choices[0].message.content)
print("例 1：信息提取")
print(f"  输入: {user_input}")
print(f"  提取: {json.dumps(result, ensure_ascii=False, indent=2)}")
print()

# ============================================================
# 例 2：复杂 JSON Schema（带数组和嵌套对象）
# ============================================================
SYSTEM_ANALYZER = (
    "分析以下代码片段，返回 JSON：\n"
    '{\n'
    '  "language": "推断的编程语言",\n'
    '  "functions": [{"name": "函数名", "params": ["参数列表"], "return_type": "返回类型"}],\n'
    '  "complexity": "low|medium|high",\n'
    '  "suggestions": ["改进建议列表"]\n'
    '}'
)

code = """
def calculate_fib(n: int) -> list[int]:
    result = [0, 1]
    for i in range(2, n):
        result.append(result[i-1] + result[i-2])
    return result
"""

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": SYSTEM_ANALYZER},
        {"role": "user", "content": f"分析以下代码：\n{code}"}
    ],
    response_format={"type": "json_object"},
    temperature=0.0
)

analysis = json.loads(response.choices[0].message.content)
print("例 2：代码分析（结构化输出）")
print(json.dumps(analysis, ensure_ascii=False, indent=2))

# ---- 动手实验 ----
# 1. 去掉 response_format={"type": "json_object"}，观察模型是否仍然返回 JSON
#    （有时可以，但不保证——这就是需要强制的原因）
# 2. 修改 JSON Schema，增加更多字段
# 3. 思考：如果模型返回的 JSON 格式不对（比如多了逗号），
#    json.loads() 会抛异常——你该怎么处理？
