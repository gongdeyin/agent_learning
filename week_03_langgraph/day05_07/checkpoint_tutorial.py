"""
=============================================================================
文件: checkpoint_tutorial.py — Checkpoint 专门教程 (P0 补强)
目标: 系统讲解 LangGraph 的持久化机制 — 让 Agent 拥有"记忆"和"回放"能力
学习方式: 三个实验逐步深入:
    Part 1: MemorySaver + thread_id — 多轮对话状态持久化
    Part 2: get_state / update_state — 状态检查与 time-travel 调试
    Part 3: SQLite 持久化 — 进程重启后记忆不丢失 (生产级)

前置知识: week_03/day03_04/agent_state.py (Reducer/State) + basic_graph.py
=============================================================================

类比提示 (关键!):
- Java:   Checkpoint ≈ Redis Session + Spring StateMachine 的快照保存
          thread_id ≈ HTTP Session ID / 用户会话标识
          time-travel ≈ 数据库回滚 (ROLLBACK) 到某个事务点
- JS:     Checkpoint ≈ Redux DevTools 的 "Time Travel Debugging"
          thread_id ≈ 聊天窗口的 conversation id (如 ChatGPT 的会话)
- iOS:    ≈ SceneDelegate 保存/恢复 App 状态, thread 是 App 的一个"草稿会话"

为什么需要 Checkpoint?
- 没有 Checkpoint: 每次 graph.invoke() 都从零开始, 没有多轮记忆
- 有 Checkpoint:    按 thread_id 保存每个节点的状态快照,
                    下次同一 thread_id 调用时自动恢复上下文
=============================================================================
"""

import os
import operator
from typing import TypedDict, Annotated

# LangGraph 核心
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

# 模拟 LLM — 本教程不依赖真实 API Key, 用"回声函数"演示状态流转
# 类比: Java 里的 Stub / Mock 服务, 教学时不需要真实后端
def fake_llm_reply(user_text: str, turn: int) -> str:
    """模拟 LLM 回复: 记录轮次, 证明状态确实被持久化了。"""
    return f"[第{turn}轮回复] 我已记住你的话: '{user_text[:30]}' (来自持久化状态)"


# ============================================================
# Part 1: MemorySaver + thread_id — 多轮对话状态持久化
# ============================================================

class ChatState(TypedDict):
    """对话状态。

    - messages: 用 Annotated[list, operator.add] 追加合并 (复习 week_03 Reducer)
                这是"记忆累积"的关键 — 每次 invoke 都在已有消息上追加
    - turn: 普通 int 字段, 覆盖式更新。持久化后会自动从 checkpoint 恢复
    """
    messages: Annotated[list, operator.add]
    turn: int


def chat_node(state: ChatState) -> dict:
    """对话节点: 读取当前状态, 回复后把消息写回状态。"""
    turn = state.get("turn", 0) + 1
    user_msg = state["messages"][-1]  # 取用户最新一条消息
    reply = fake_llm_reply(user_msg, turn)
    return {
        "messages": [f"assistant: {reply}"],  # 追加合并
        "turn": turn,                          # 覆盖式更新
    }


def build_chat_graph(checkpointer=None):
    """构建最简单的单节点对话图。

    Args:
        checkpointer: None → 无持久化 (对照组); MemorySaver() → 有持久化
    """
    builder = StateGraph(ChatState)
    builder.add_node("chat", chat_node)
    builder.add_edge(START, "chat")
    builder.add_edge("chat", END)
    return builder.compile(checkpointer=checkpointer)


def part1_memory_saver_demo():
    """实验 1: 有 Checkpoint vs 无 Checkpoint 的对比。"""
    print("=" * 70)
    print("Part 1: MemorySaver + thread_id — 多轮对话状态持久化")
    print("=" * 70)

    # ---------- 对照组: 没有 checkpointer ----------
    print("\n【对照组】不传 checkpointer:")
    graph_no_cp = build_chat_graph(checkpointer=None)
    r1 = graph_no_cp.invoke({"messages": ["你好"]})
    r2 = graph_no_cp.invoke({"messages": ["还在吗?"]})
    print(f"  第1次: turn={r1['turn']}, {r1['messages'][-1]}")
    print(f"  第2次: turn={r2['turn']}, {r2['messages'][-1]}")
    print("  → 每次都是 turn=1, 状态在两次 invoke 之间被丢弃 (无记忆)")

    # ---------- 实验组: MemorySaver + thread_id ----------
    print("\n【实验组】MemorySaver + thread_id:")
    memory = MemorySaver()
    graph_cp = build_chat_graph(checkpointer=memory)

    # 同一个 thread_id → 状态延续
    # 注意: invoke 只传 messages, 不传 turn — turn 从 checkpoint 自动恢复
    config = {"configurable": {"thread_id": "conversation-1"}}
    r1 = graph_cp.invoke({"messages": ["你好"]}, config)
    r2 = graph_cp.invoke({"messages": ["我上次说了什么?"]}, config)

    print(f"  第1轮 (thread=conversation-1): turn={r1['turn']}, {r1['messages'][-1]}")
    print(f"  第2轮 (thread=conversation-1): turn={r2['turn']}, {r2['messages'][-1]}")
    print("  → turn 从 1 递增到 2, 同一 thread 下状态被持久化!")

    # 不同的 thread_id → 状态隔离 (像两个独立的聊天窗口)
    print("\n【thread 隔离】不同 thread_id 互不影响:")
    config_b = {"configurable": {"thread_id": "conversation-2"}}
    rb = graph_cp.invoke({"messages": ["新会话"]}, config_b)
    print(f"  thread=conversation-2: turn={rb['turn']}, {rb['messages'][-1]}")
    print(f"  → turn 又从 1 开始, 说明不同 thread 是完全独立的状态空间")
    print(f"  → 类比: iOS 上两个不同的聊天会话 / Java 里两个不同的 Session")

    # 查看 Checkpoint 内部存储了什么
    print("\n【Checkpoint 内部】同一 thread 的状态快照:")
    checkpoints = list(memory.list(config))
    print(f"  已保存 {len(checkpoints)} 个 checkpoint")
    for cp in checkpoints:
        cid = cp.checkpoint["id"][:16]
        turn = cp.checkpoint["channel_values"].get("turn")
        print(f"    - checkpoint_id={cid}... turn={turn}")


# ============================================================
# Part 2: get_state / update_state — time-travel 调试
# ============================================================

def part2_time_travel_demo():
    """实验 2: 状态检查 + 回放/修改历史 (调试神器)。"""
    print("\n" + "=" * 70)
    print("Part 2: get_state / update_state — time-travel 调试")
    print("=" * 70)

    memory = MemorySaver()
    graph = build_chat_graph(checkpointer=memory)
    config = {"configurable": {"thread_id": "debug-1"}}

    # 连续执行三轮 (不传 turn, 让它自然递增)
    for msg in ["第一轮提问", "第二轮提问", "第三轮提问"]:
        graph.invoke({"messages": [msg]}, config)
    print("\n已执行 3 轮对话 (turn 应递增到 3)")

    # ---------- get_state: 查看当前状态 ----------
    current = graph.get_state(config)
    print(f"\n[get_state] 当前 thread 状态:")
    print(f"  - turn = {current.values.get('turn')}")
    print(f"  - messages 数量 = {len(current.values.get('messages', []))}")
    print(f"  - 当前 checkpoint_id = {current.config['configurable']['checkpoint_id'][:16]}...")
    print(f"  - next 节点 = {current.next} (空 = 已执行完)")

    # ---------- 回放: 回到第 1 轮之后的状态 ----------
    print("\n[time-travel] 回放到第 1 轮 (turn=1) 的 checkpoint:")
    # 注意: memory.list() 返回顺序是"最新在前", 需筛选 turn==1 的 checkpoint
    checkpoints = list(memory.list(config))
    first_cp_config = next(
        cp.config for cp in checkpoints
        if cp.checkpoint["channel_values"].get("turn") == 1
    )
    past_state = graph.get_state(first_cp_config)
    print(f"  - 回放后的 turn = {past_state.values.get('turn')}  ← 回到了第 1 轮!")
    print(f"  - 类比: Redux DevTools 拖动时间轴 / Git checkout 到旧 commit")

    # ---------- update_state: 修改历史后重放 ----------
    print("\n[update_state] 修改消息内容并重放:")
    graph.update_state(
        config,
        {"messages": ["[被修改的消息] 替换后的内容"]},
        as_node="chat",  # 假装这是 chat 节点产生的更新
    )
    replay = graph.invoke(None, config)  # None = 从当前 checkpoint 继续
    print(f"  - 重放后最后一条消息: {replay['messages'][-1]}")
    print(f"  - 说明: 可以在任意 checkpoint 分叉出一条新时间线 (类比 Git branch)")

    # ---------- 分叉时间线 ----------
    print("\n[分叉] 基于第 1 轮的 checkpoint 开新分支:")
    fork = graph.invoke(
        {"messages": ["分支上的新问题"]},
        {"configurable": {
            "thread_id": "debug-1",
            "checkpoint_id": first_cp_config["configurable"]["checkpoint_id"],
        }},
    )
    print(f"  - 分叉执行结果: {fork['messages'][-1]}")
    print(f"  - 类比: 数据库 SAVEPOINT + 回滚, 或 Git branch from old commit")


# ============================================================
# Part 3: SQLite 持久化 — 进程重启后记忆不丢失
# ============================================================

def part3_sqlite_demo():
    """实验 3: SQLite 磁盘持久化 (生产级)。

    注意: langgraph 0.6+ 中 SQLite 支持位于独立的
    `langgraph-checkpoint-sqlite` 包, 需要单独安装:
        pip install langgraph-checkpoint-sqlite
    若未安装, 本实验会优雅降级并提示安装命令。
    """
    print("\n" + "=" * 70)
    print("Part 3: SQLite 持久化 — 进程重启后记忆不丢失")
    print("=" * 70)

    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
        import tempfile

        # 使用临时文件模拟生产 SQLite 数据库文件
        db_path = os.path.join(tempfile.gettempdir(), "agent_checkpoints.sqlite")

        print(f"\n[创建] SQLite 数据库文件: {db_path}")
        print("  → 与 MemorySaver 的区别: 数据写入磁盘, 进程重启后仍存在")

        # 注意: SqliteSaver 是 context manager (with 块), 保证事务正确提交
        with SqliteSaver.from_conn_string(db_path) as saver:
            graph = build_chat_graph(checkpointer=saver)
            config = {"configurable": {"thread_id": "sqlite-conv"}}

            graph.invoke({"messages": ["第一次: 记住这句话"]}, config)
            graph.invoke({"messages": ["第二次: 我还记得吗?"]}, config)
            print(f"  当前 turn = {graph.get_state(config).values.get('turn')}")

        # 模拟"进程重启" — 重新打开同一个数据库文件
        print("\n[重启] 模拟服务重启, 重新打开同一数据库文件:")
        with SqliteSaver.from_conn_string(db_path) as saver2:
            graph2 = build_chat_graph(checkpointer=saver2)
            config2 = {"configurable": {"thread_id": "sqlite-conv"}}
            state = graph2.get_state(config2)
            print(f"  重启后恢复的 turn = {state.values.get('turn')}  ← 记忆没有丢失!")
            print(f"  重启后恢复的消息数 = {len(state.values.get('messages', []))}")
            print("  → 类比: Java 服务重启后 Redis/MySQL 中的数据仍在")

        # 清理临时文件
        if os.path.exists(db_path):
            os.remove(db_path)
            print("\n[清理] 已删除临时数据库文件")

    except ImportError as e:
        print(f"\n[跳过] SQLite 支持未安装: {e}")
        print("""
  安装方法:
      pip install langgraph-checkpoint-sqlite

  安装后重新运行本文件即可体验 SQLite 持久化。
  替代方案 (不依赖 SQLite):
      - 用 Redis:      langgraph-checkpoint-redis
      - 用 Postgres:   langgraph-checkpoint-postgres
      - 用 DynamoDB:   langgraph-checkpoint-dynamodb
  核心概念一致: 只要实现 BaseCheckpointSaver 接口即可。
        """)


# ============================================================
# 主入口
# ============================================================

if __name__ == "__main__":
    part1_memory_saver_demo()
    part2_time_travel_demo()
    part3_sqlite_demo()

    print("\n" + "=" * 70)
    print("小结: Checkpoint 三板斧")
    print("=" * 70)
    print("""
  1. 编译时传入 checkpointer → 获得持久化能力
     graph = workflow.compile(checkpointer=MemorySaver())
     graph = workflow.compile(checkpointer=SqliteSaver.from_conn_string("db.sqlite"))

  2. invoke 时带 thread_id → 定位到某个"会话"
     config = {"configurable": {"thread_id": "conversation-1"}}

  3. 调试三件套 → 查看/回放/修改状态
     graph.get_state(config)      # 查看当前状态
     graph.update_state(config, {...}, as_node="node_name")  # 修改状态
     memory.list(config)          # 列出所有历史 checkpoint (time-travel)

  与 week_06 的联系:
     content_team_graph.py 里的 interrupt 人工确认, 正是基于 Checkpoint
     实现的 — 暂停时把状态存为 checkpoint, 继续时从 checkpoint 恢复。
    """)

"""
============================================================
动手实验建议:
1. 把 fake_llm_reply 替换为真实 ChatOpenAI, 体验真实多轮对话记忆
2. 用 thread_id 实现"多用户隔离": 每个用户一个 thread
3. 用 get_state 实现"断点续聊": 用户离开后回来, 恢复上次状态
4. 结合 interrupt: 人工审核暂停 → 审核通过 → update_state 继续
5. 用 SQLite 持久化后, 重启 uvicorn 服务验证记忆仍在
============================================================
"""
