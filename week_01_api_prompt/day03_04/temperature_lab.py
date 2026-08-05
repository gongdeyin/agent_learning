"""
第1周 Day 3-4：Temperature 参数实验
=====================================
目标：理解 temperature 如何控制模型输出的随机性

类比理解：
  拉霸机（slot machine）的概率分布——temperature 越低，
  模型越倾向于选择"最高概率"的 token（确定但无聊）；
  temperature 越高，低概率 token 也有机会被选中（有创意但可能胡说）。

Run: python week_01_api_prompt/day03_04/temperature_lab.py
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("DEEPSEEK_BASE_URL")
model_name = os.getenv("DEEPSEEK_MODEL")
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"), 
    base_url=os.getenv("DEEPSEEK_BASE_URL"))

PROMPT = "用一句话描述春天的感觉"

# 测试不同的 temperature 值
temperatures = [0.0, 0.3, 0.7, 1.0, 1.5]

for temp in temperatures:
    print(f"{'=' * 60}")
    print(f"Temperature: {temp}")
    print(f"{'-' * 60}")
    
    # 同一个 prompt，同一个 temperature 跑 3 次观察一致性
    for run in range(3):
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "你是一个诗人"},
                {"role": "user", "content": PROMPT}
            ],
            temperature=temp,
            max_tokens=100
        )
        print(f"  第 {run + 1} 次: {response.choices[0].message.content}")
    print()

# ---- 动手实验 ----
# 1. 改成"解释量子计算"，观察 temperature 对事实性内容的影响
#    （事实性内容应该用低 temperature，创意性内容用高 temperature）
# 2. 尝试 temperature=2.0（上限），看是否开始胡说八道
# 3. 思考：如果你在做代码生成 Agent，temperature 设多少合适？为什么？
