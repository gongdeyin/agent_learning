"""
=============================================================================
文件: debate_agent.py
目标: 辩论模式 — 两个 Agent 互相看到对方消息，3 轮后主持人总结
学习方式: 理解 Multi-Agent 的反驳/辩论模式 — 不同视角碰撞产生更好结果
=============================================================================

图拓扑:
    START → agent_a → agent_b → agent_a → agent_b → agent_a → agent_b → moderator → END
              (第1轮)   (第1轮)   (第2轮)   (第2轮)   (第3轮)   (第3轮)

类比提示:
- Java: 辩论 ≈ 两个线程交替执行，共享同一个状态 (messages)
        每个 Agent 都看到对方的上一轮发言
- JS:   ≈ 两个 Web Worker 交替处理消息队列
- 核心价值: 对抗性协作 — 通过互相质疑和反驳，发现盲点
        类似代码 review 中的 "反驳式审查" 或 "红队/蓝队"
"""

import os
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END

# ============================================================
# Python 语法提示:
# 辩论的关键: 两个 Agent 有自己的立场提示词，但共享消息历史
# 通过 round counter 控制辩论轮数 (防止死循环)
# Java: while (round < MAX_ROUNDS) { response_a = agentA.reply(history); response_b = agentB.reply(history); round++; }
# ============================================================

# -----------------------------------------------------------
# 1. LLM 配置 (两个不同"人格"的 Agent)
# -----------------------------------------------------------

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.5,  # 辩论需要一定创造性
    api_key=os.getenv("OPENAI_API_KEY"),
)

# -----------------------------------------------------------
# 2. 辩论提示词 — 两个对立的视角
# -----------------------------------------------------------

AGENT_A_PROMPT = """你是 "技术乐观派 Alex"。你的立场:
- 你相信技术能解决人类大部分问题
- 你支持快速发展 AI，认为好处远大于风险
- 你擅长用数据和案例支持你的观点
- 你需要回应对方的反驳并提出新的论据

当前是第 {round_num} 轮辩论。请阅读对方上一轮的发言，然后:
1. 指出对方论点中的漏洞
2. 用新证据或新角度支持你的立场
3. 保持礼貌但坚定

辩论主题: {topic}"""

AGENT_B_PROMPT = """你是 "技术审慎派 Blake"。你的立场:
- 你相信技术发展需要谨慎和控制
- 你担心 AI 快速发展带来的安全、伦理和就业风险
- 你擅长用逻辑推理和反例挑战对方观点
- 你需要回应对方的反驳并提出新的顾虑

当前是第 {round_num} 轮辩论。请阅读对方上一轮的发言，然后:
1. 指出对方论点中的漏洞
2. 用新证据或新角度支持你的立场
3. 保持礼貌但坚定

辩论主题: {topic}"""

MODERATOR_PROMPT = """你是辩论主持人。辩论已经进行了 {rounds} 轮。

请总结双方核心论点，然后给出你的中立评判:
1. 双方各有哪些有力的论点？
2. 哪些论点被有效反驳了？
3. 是否有共识点？
4. 最终评判: 哪一方的论证更充分？

辩论主题: {topic}

辩论记录:
{transcript}

请撰写总结报告 (Markdown 格式)。"""

# -----------------------------------------------------------
# 3. 图节点
# -----------------------------------------------------------

def agent_a_node(state: dict) -> dict:
    """Agent A 的发言节点。"""
    round_num = state.get("round", 0) + 1
    topic = state.get("topic", "")
    messages = state.get("messages", [])
    
    prompt = AGENT_A_PROMPT.format(round_num=round_num, topic=topic)
    full_messages = [SystemMessage(content=prompt)] + list(messages)
    response = llm.invoke(full_messages)
    
    print(f"\n[Alex - 第{round_num}轮] {response.content[:150]}...")
    
    return {
        "messages": [response],
        "round": round_num,
    }


def agent_b_node(state: dict) -> dict:
    """Agent B 的发言节点。"""
    round_num = state.get("round", 0)
    topic = state.get("topic", "")
    messages = state.get("messages", [])
    
    prompt = AGENT_B_PROMPT.format(round_num=round_num, topic=topic)
    full_messages = [SystemMessage(content=prompt)] + list(messages)
    response = llm.invoke(full_messages)
    
    print(f"\n[Blake - 第{round_num}轮] {response.content[:150]}...")
    
    return {"messages": [response]}


def should_continue_debate(state: dict) -> Literal["agent_a", "moderator"]:
    """辩论继续还是结束？"""
    current_round = state.get("round", 0)
    max_rounds = state.get("max_rounds", 3)
    
    if current_round < max_rounds:
        return "agent_a"  # 继续下一轮
    return "moderator"


def moderator_node(state: dict) -> dict:
    """主持人总结辩论。"""
    topic = state.get("topic", "")
    rounds = state.get("round", 0)
    messages = state.get("messages", [])
    
    # 提取辩论记录
    transcript_parts = []
    for i, msg in enumerate(messages):
        role = "Alex (乐观派)" if i % 2 == 0 else "Blake (审慎派)"
        content = getattr(msg, "content", "")[:300]
        transcript_parts.append(f"[{role}]: {content}")
    
    transcript = "\n\n".join(transcript_parts)
    
    prompt = MODERATOR_PROMPT.format(
        rounds=rounds,
        topic=topic,
        transcript=transcript,
    )
    
    response = llm.invoke([
        SystemMessage(content="你是一个公正的辩论主持人。"),
        HumanMessage(content=prompt),
    ])
    
    return {"messages": [response], "verdict": response.content}


# -----------------------------------------------------------
# 4. 构建图
# -----------------------------------------------------------

def build_debate_graph(max_rounds: int = 3):
    """构建辩论图。
    
    agent_a → agent_b → agent_a → agent_b → ... → moderator → END
    """
    workflow = StateGraph(dict)
    
    workflow.add_node("agent_a", agent_a_node)
    workflow.add_node("agent_b", agent_b_node)
    workflow.add_node("moderator", moderator_node)
    
    workflow.set_entry_point("agent_a")
    
    # agent_a 发言后 → agent_b
    workflow.add_edge("agent_a", "agent_b")
    
    # agent_b 发言后 → 判断是否继续
    workflow.add_conditional_edges(
        "agent_b",
        should_continue_debate,
        {"agent_a": "agent_a", "moderator": "moderator"},
    )
    
    workflow.add_edge("moderator", END)
    
    return workflow.compile()


# -----------------------------------------------------------
# 5. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    graph = build_debate_graph(max_rounds=3)
    
    topics = [
        "AI 的发展速度应该加速还是减速？",
    ]
    
    for topic in topics:
        print("=" * 70)
        print(f"辩论主题: {topic}")
        print("=" * 70)
        
        # 开场陈述: Agent A 先发言
        opening = HumanMessage(content=f"请就以下主题发表你的开场陈述: {topic}")
        
        result = graph.invoke({
            "messages": [opening],
            "topic": topic,
            "round": 0,
            "max_rounds": 3,
        })
        
        if "verdict" in result:
            print(f"\n{'='*70}")
            print("主持人总结:")
            print(f"{'='*70}")
            print(result["verdict"][:1000])

"""
============================================================
动手实验建议:
1. 改变辩论轮数 (1/3/5)，观察论点深度的变化
2. 每个 Agent 用不同的 LLM 模型 (如 GPT-4 vs Claude)
3. 添加观众投票节点: 每轮后让第三个 LLM "观众" 投票
4. 实现"反驳+让步"模式: Agent 可以部分接受对方观点后继续辩论
5. 记录每次辩论，分析哪个 Agent 的胜率更高
============================================================
"""
