"""
第1周 Day 1-2：第一个 LLM API 请求
===================================
目标：跑通 OpenAI API，理解 system/user/assistant 三个角色的区别

Run:
    source venv/bin/activate
    python week-01-api-prompt/day01-02/hello_llm.py

前置：
    1. 注册 OpenAI 账号，获取 API key: https://platform.openai.com/api-keys
    2. 复制 .env.example 为 .env，填入 OPENAI_API_KEY=sk-xxx
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()  # 加载 .env 文件中的环境变量

# ---- Python 语法提示 ----
# 实例化不需要 new 关键字（Java: new OpenAI() → Python: OpenAI()）
# OpenAI() 自动从环境变量读取 OPENAI_API_KEY
# ---- Java 类比 ----
# 这等价于你在 Spring Boot 的 application.yml 里配置了 api.key，
# 然后在代码里 @Value("${api.key}") 注入
client = OpenAI()

# ---- Python 语法提示 ----
# messages 是一个 list[dict]——等价于 Java 的 List<Map<String, String>>
# f-string（f"..."）= JS 的模板字符串 `...${}...`
# ---- 核心概念 ----
# system: 设定 AI 的角色和行为边界（不会被用户看到）
# user:   用户的实际输入
# assistant: AI 的回复 / 你手动追加的历史上下文

messages: list[dict] = [
    {
        "role": "system",
        "content": (
            "你是一个 Python 专家。"
            "回答时请对比 Java，帮助有 Java 经验的开发者理解 Python。"
            "保持回答简洁，不超过 200 字。"
        )
    },
    {
        "role": "user",
        "content": "解释 Python 的装饰器（decorator）"
    }
]

# ---- Python 语法提示 ----
# 命名参数调用的写法（类似 Swift 的 argument labels）
# temperature: 0=完全确定，0.7=平衡，1.5=非常随机
response = client.chat.completions.create(
    model="gpt-4o-mini",      # 性价比最高的模型
    messages=messages,
    temperature=0.7,
    max_tokens=300             # 限制回复长度
)

# ---- Python 语法提示 ----
# response 对象是 Pydantic 模型——用 . 访问属性，等价于 Java 的 getter 链
# response.choices[0].message.content ≈ response.getChoices().get(0).getMessage().getContent()
answer = response.choices[0].message.content

# ---- Python 语法提示 ----
# print() = Java 的 System.out.println()
# f-string 里的 {变量} = JS 模板字符串 `${变量}`
print("=" * 60)
print("🤖 AI 回复：")
print("-" * 60)
print(answer)
print("-" * 60)
print(f"模型: {response.model}")
print(f"消耗 Token: {response.usage.total_tokens}")
print(f"  - 输入: {response.usage.prompt_tokens}")
print(f"  - 输出: {response.usage.completion_tokens}")

# ---- 动手实验 ----
# 读完注释中的 Java 类比后，尝试以下修改：
# 1. 改 system prompt → 设定不同角色观察输出变化
# 2. 改 user content → 问不同问题
# 3. 改 temperature 0 → 1.5 → 观察确定性变化
# 4. 换 model "gpt-4o" → 对比速度和质量
# 5. 加 max_tokens=50 → 看回复被截断的效果
