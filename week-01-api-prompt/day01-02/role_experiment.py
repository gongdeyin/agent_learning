"""
第1周 Day 1-2：System Prompt 角色实验
=======================================
目标：直观感受 system prompt 如何影响 AI 的行为和输出风格

Run: python week-01-api-prompt/day01-02/role_experiment.py
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()  # 加载 .env 文件中的环境变量

# ---- DeepSeek 客户端配置 ----
# 相比于原版直接用 OpenAI()，这里显式指定 DeepSeek 的 API 地址和密钥
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
)

# 同一个问题，三种不同的系统提示词
# 观察 AI 如何根据 system prompt "扮演不同角色"

QUESTION = "写一个快速排序算法"

# ---- 角色 1: 技术专家（你熟悉的风格）----
SYSTEM_EXPERT = (
    "你是一名资深后端工程师，精通 C/C++"
    "回答时注释标注含义"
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

# 和 hello_llm.py 保持一致：开启深度思考时用 deepseek-reasoner
reasoning_mode = os.getenv("DEEPSEEK_REASONING", "false").lower() == "true"
model = "deepseek-reasoner" if reasoning_mode else os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

for role_name, system_prompt in roles:
    print("=" * 60, flush=True)
    print(f"角色: {role_name}（模型: {model}）", flush=True)
    print("-" * 60, flush=True)
    
    try:
        # ---- 构建请求参数（和 hello_llm.py 一致）----
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": QUESTION},
            ],
            "stream": True,
            "max_tokens": 2000 if reasoning_mode else 400,
            "timeout": 30.0,
        }
        if not reasoning_mode:
            kwargs["temperature"] = 0.7  # reasoner 不支持 temperature

        stream = client.chat.completions.create(**kwargs)

        # ---- 流式接收：思考过程 → 最终回答 ----
        reasoning_buffer = ""
        answer_buffer = ""
        in_thinking = reasoning_mode

        for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if not delta:
                continue

            # 深度思考：先流式输出 reasoning_content
            if reasoning_mode and hasattr(delta, "reasoning_content") and delta.reasoning_content:
                if in_thinking:
                    if not reasoning_buffer:
                        print(f"\n🧠 思考过程:", flush=True)
                        print("-" * 40, flush=True)
                    print(delta.reasoning_content, end="", flush=True)
                    reasoning_buffer += delta.reasoning_content

            # 思考结束，开始最终回答
            if reasoning_mode and hasattr(delta, "content") and delta.content:
                if in_thinking and reasoning_buffer:
                    print("\n" + "-" * 40, flush=True)
                    print("🤖 最终回答:", flush=True)
                    in_thinking = False
                elif not in_thinking and not answer_buffer:
                    print("\n🤖: ", end="", flush=True)
                print(delta.content, end="", flush=True)
                answer_buffer += delta.content

            # 普通模式：直接流式输出
            if not reasoning_mode and hasattr(delta, "content") and delta.content:
                if not answer_buffer:
                    print("\n🤖: ", end="", flush=True)
                print(delta.content, end="", flush=True)
                answer_buffer += delta.content

        print()  # 换行
    except Exception as e:
        print(f"\n[错误] API 调用失败: {e}")
    print()

# ---- 动手实验 ----
# 1. 添加第 4 个角色："产品经理"——让 AI 用非技术语言描述需求
# 2. 修改 QUESTION，观察不同角色对同一问题的回答差异
# 3. 尝试把 system prompt 的内容放到 user message 里（不设 system 角色）
#    对比输出差异——这就是 system/user 的本质区别
