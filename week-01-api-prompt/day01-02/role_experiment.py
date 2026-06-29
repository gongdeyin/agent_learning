"""
第1周 Day 1-2：System Prompt 角色实验
=======================================
目标：直观感受 system prompt 如何影响 AI 的行为和输出风格

Run: python week-01-api-prompt/day01-02/role_experiment.py
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

# 同一个问题，三种不同的系统提示词
# 观察 AI 如何根据 system prompt "扮演不同角色"

QUESTION = "写一个计算斐波那契数列的函数"

# ---- 角色 1: 技术专家（你熟悉的风格）----
SYSTEM_EXPERT = (
    "你是一名资深后端工程师，精通 Java 和 Python。"
    "回答时给出 Python 代码，并用注释标注 Java 等价写法。"
)

# ---- 角色 2: 编程老师（面向初学者）----
SYSTEM_TEACHER = (
    "你是一名耐心的编程老师，学生是零基础初学者。"
    "用最简单的语言解释，避免术语，多用类比。"
)

# ---- 角色 3: 代码审查者（挑刺模式）----
SYSTEM_REVIEWER = (
    "你是一名严格的代码审查者。"
    "指出代码中的任何潜在问题、性能隐患、边界条件缺失。"
    "批评要具体，不要泛泛而谈。"
)

roles = [
    ("技术专家", SYSTEM_EXPERT),
    ("编程老师", SYSTEM_TEACHER),
    ("代码审查者", SYSTEM_REVIEWER),
]

for role_name, system_prompt in roles:
    print("=" * 60)
    print(f"角色: {role_name}")
    print("-" * 60)
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": QUESTION}
        ],
        temperature=0.7,
        max_tokens=400
    )
    print(response.choices[0].message.content)
    print()

# ---- 动手实验 ----
# 1. 添加第 4 个角色："产品经理"——让 AI 用非技术语言描述需求
# 2. 修改 QUESTION，观察不同角色对同一问题的回答差异
# 3. 尝试把 system prompt 的内容放到 user message 里（不设 system 角色）
#    对比输出差异——这就是 system/user 的本质区别
