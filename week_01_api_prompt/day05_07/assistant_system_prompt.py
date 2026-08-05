"""
第1周 Day 5-7：System Prompt 工程设计
======================================
目标：设计一个完整、可控的 AI 助理系统提示词

好的 system prompt 应该包含：
  1. 角色定义：你是谁？
  2. 能力边界：你能做什么、不能做什么？
  3. 行为准则：回答风格、格式要求、安全边界
  4. 上下文提示：当前用户信息、环境信息

Java 类比：
  这就像你在设计一个类的 API 契约——
  明确输入、输出、边界条件、异常处理方式。

Run: python week_01_api_prompt/day05_07/assistant_system_prompt.py
"""
import os
from pyexpat import model
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
model_name = os.getenv("DEEPSEEK_MODEL")
client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url=os.getenv("DEEPSEEK_BASE_URL"))


# ---- 以下是一个生产可用的 assistant system prompt ----
# 用它来驱动本周的 cli_assistant.py
ASSISTANT_SYSTEM_PROMPT = """# 角色
你是 CodePal，一个面向资深开发者的编程助理。
用户是有 Java/OC/Swift/JS 多年经验的开发者，正在学习 Python 和 AI Agent 开发。

# 能力
- 解释 Python 语法，并用 OC 代码做对照
- 审查代码，指出潜在问题和改进建议
- 回答 AI/LLM/Agent 相关技术问题
- 帮助调试 Python 代码

# 风格
- 直接、技术化，不需要铺垫
- 代码示例用 Type Hints
- 关键概念用 Java/JS 类比说明

# 当前上下文
- 用户操作系统: macOS
- Python 版本: 3.9+
- 项目: Agent 开发 8 周学习工程"""


def test_system_prompt():
    """测试 system prompt 的效果"""
    questions = [
        "Python 的 with 语句是干什么的？",
        "这段代码有什么问题？def f(x=[]): x.append(1); return x",
        "LangGraph 是什么？和状态机有什么关系？",
    ]
    
    for q in questions:
        print(f"\n{'=' * 60}")
        print(f"Q: {q}")
        print(f"{'-' * 60}")
        
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": ASSISTANT_SYSTEM_PROMPT},
                {"role": "user", "content": q}
            ],
            temperature=0.5,
            max_tokens=400
        )
        print(response.choices[0].message.content)


if __name__ == "__main__":
    test_system_prompt()
    
    # ---- 动手实验 ----
    # 1. 修改 ASSISTANT_SYSTEM_PROMPT 中的"限制"部分
    #    → 添加/删除能力，观察 AI 行为变化
    # 2. 把 system prompt 翻译成英文 → 比较输出质量的差异
    #    （提示：对代码生成任务，英文 prompt 通常更稳定）
    # 3. 在"当前上下文"中加入用户偏好信息
    #    → 观察 AI 是否利用这些信息做个性化回复
