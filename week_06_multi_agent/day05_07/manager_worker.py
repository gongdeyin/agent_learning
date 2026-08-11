"""
=============================================================================
文件: manager_worker.py — Manager-Worker 分层多 Agent 模式 (P1 补强)
目标: 掌握"领导-员工"式的多 Agent 协作 —— 这是生产环境最常见的
      多 Agent 架构（对比: day03_04 的辩论是"平级对抗"，本文件是"上下级分工"）

图拓扑 (不带审核):
    START → manager(拆解任务) → Send*N → workers(并行执行) → supervisor(汇总) → END

图拓扑 (含 interrupt 人工审批):
    START → manager(拆解任务) → [interrupt] → Send*N → workers(并行) → supervisor → END
             │                                  │
             │ (驳回: 重新拆解)                  │ (通过: 继续执行)
             └────────── manager ←──────────────┘

    // 说明:
    // 1. interrupt 是 manager 之后的暂停点 (加 checkpointer + interrupt_before),
    //    不是独立节点; 人工审批拆解结果, 通过才 Send 分发。
    // 2. 驳回时用同一 thread_id 调 invoke(None, config) 续跑 → 回到 manager
    //    重新拆解 (checkpoint 保证状态不丢)。
    // 3. workers 是 Send 动态分裂出的 N 个并行分支, 各自独立 state,
    //    结果经 operator.add Reducer 合并进全局 results, 再收敛到 supervisor。
    // mermaid:
    //   flowchart TD
    //     START --> manager
    //     manager -->|"分发 Send*N"| workers
    //     workers -->|"Reducer 合并"| supervisor
    //     supervisor --> END
    //     manager -.->|"人工审批"| interrupt
    //     interrupt -->|"驳回"| manager
    //     interrupt -->|"通过"| workers

学习方式:
    Part 1: 核心概念 + 与现有三种模式对比
    Part 2: 最小可运行的 Manager-Worker 图 (用 Send API 动态分发)
    Part 3: 真实 LLM 接入 + 生产中注意点

类比提示 (关键!):
- Java:   Manager ≈ 项目经理/DispatcherServlet（路由请求）
          Worker  ≈ 各业务 Service（真正干活的人）
          Send    ≈ CompletableFuture / ExecutorService.submit（任务分发）
- JS:     Manager ≈ 主线程，Worker ≈ Worker Threads / 微服务调用
- iOS:    ≈ OperationQueue：一个队列把任务分给多个 Operation 并行跑

为什么要 Manager-Worker?
  - 单个 LLM 上下文有限，让"一个小 LLM"各管一小块 → 省 token、更专注
  - 任务可并行 → 比顺序执行快 N 倍（类比: 线程池 vs 单线程）
  - 分工明确 → 每个 Worker 的 prompt 简单，输出质量更稳定
=============================================================================
"""

import os
import operator
from typing import TypedDict, Annotated

from dotenv import load_dotenv
load_dotenv()  # 自动加载项目根目录 .env, 无需手动 export

from langgraph.graph import StateGraph, START, END
# 新版 langgraph: Send 从 langgraph.types 导入 (旧版是 langgraph.constants)
from langgraph.types import Send

# 可选: 真实 LLM 接入 (未配置 Key 时自动降级为模拟)
# DeepSeek 兼容 OpenAI API 格式, 只需改 base_url, 无需换包
try:
    from langchain_openai import ChatOpenAI
    LLM = ChatOpenAI(
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        api_key=os.getenv("DEEPSEEK_API_KEY"),
    ) if os.getenv("DEEPSEEK_API_KEY") else None
except Exception:
    LLM = None


# ============================================================
# Part 1: 核心概念
# ============================================================

def part1_concepts():
    print("=" * 66)
    print("Part 1: Manager-Worker 核心概念")
    print("=" * 66)
    print("""
┌─────────────────────────────────────────────────────────┐
│                     Manager (领导)                       │
│  职责: 1. 读懂用户任务  2. 拆解成子任务  3. 分发给 Worker │
└──────────────────────┬──────────────────────────────────┘
                       │ Send (任务分发)
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   ┌─────────┐   ┌─────────┐   ┌─────────┐
   │ Worker1 │   │ Worker2 │   │ Worker3 │   ← 并行执行 (类比线程池)
   │ 写引言   │   │ 写正文   │   │ 写结论   │
   └─────────┘   └─────────┘   └─────────┘
        └──────────────┼──────────────┘
                       ▼
              ┌─────────────────┐
              │  Supervisor (汇总) │  ← 收集所有 Worker 结果
              └─────────────────┘

与 week_06 其他模式的对比:
  - day01_02 two_agent    : 流水线 (A → B)，固定顺序
  - day03_04 debate       : 平级对抗 (互相反驳)，同层
  - day05_07 team+interrupt: 团队 + 人工审批
  - 本文件 Manager-Worker : 分层管理 (领导拆解 + 员工并行) ★

Send API 是核心机制 —— 它让一个节点可以"动态产生多个分支"，
每个分支带上不同的参数并发执行。类比 Java 的
CompletableFuture.supplyAsync() 动态提交多个任务。
""")


# ============================================================
# Part 2: 最小可运行示例 — 文章写作团队
# ============================================================

# ---- 状态定义 ----
class MWState(TypedDict):
    """Manager-Worker 全局状态。"""
    topic: str                  # 用户任务主题
    tasks: list                 # Manager 拆解出的子任务列表 [{id, section, instruction}]
    results: Annotated[list, operator.add]  # 所有 Worker 的产出（Reducer 追加合并）
    final_article: str          # Supervisor 汇总后的成稿


# ---- Worker 的执行函数（模拟；真实场景换成 LLM 调用）----

WORKER_PROFILES = {
    "引言": "你是引言撰写员，擅长开篇点题、吸引读者。输出 2-3 句中文引言。",
    "正文": "你是正文撰写员，擅长条理清晰的技术讲解。输出 3-5 句中文正文，分点说明。",
    "结论": "你是结论撰写员，擅长总结升华。输出 2-3 句中文结论。",
}


def execute_worker(section: str, instruction: str) -> str:
    """
    单个 Worker 的执行逻辑。
    真实场景: 这里调用 LLM (见 part3_run_real_llm)。
    模拟场景: 根据 section 类型生成不同风格的文本，用于演示流程。
    """
    style = WORKER_PROFILES.get(section, "你是普通撰写员。")
    return (
        f"[{section}] {instruction}。"
        f"（{style.split('，')[0]}产出的内容示例）"
    )


def manager_node(state: MWState) -> dict:
    """
    Manager 节点: 把主题拆解为 3 个子任务。
    注意: 节点本身只返回 dict (更新状态)，不返回 Send！
    Send 由下面的条件边函数 route_to_workers 返回。
    """
    topic = state["topic"]
    tasks = [
        {"id": "task-1", "section": "引言", "instruction": f"为「{topic}」写引言"},
        {"id": "task-2", "section": "正文", "instruction": f"为「{topic}」写正文要点"},
        {"id": "task-3", "section": "结论", "instruction": f"为「{topic}」写结论"},
    ]
    return {"tasks": tasks}


def route_to_workers(state: MWState) -> list:
    """
    条件边函数 (核心!): 把 Manager 拆出的每个子任务包装成 Send。
    每个 Send 会让图"分裂"出一个并行分支，参数就是该子任务的状态。

    类比: Java 的 CompletableFuture.supplyAsync(() -> worker(task))
          —— 一个任务列表 → N 个并发执行。
    """
    return [Send("worker", t) for t in state["tasks"]]


def worker_node(state: dict) -> dict:
    """
    单个 Worker 节点。
    注意: 每个 Send 分支会"克隆"一份状态传给这个节点，
    节点处理完自己的子任务后把结果写回全局 state (Reducer 合并)。
    """
    result = execute_worker(state["section"], state["instruction"])
    return {"results": [result]}


def supervisor_node(state: MWState) -> dict:
    """Supervisor 节点: 等所有 Worker 完成后（因为收敛到同一点），汇总成稿。"""
    parts = "\n".join(f"{r}" for r in state.get("results", []))
    final = (
        f"《{state['topic']}》成稿\n"
        f"--------------------------------\n"
        f"{parts}\n"
        f"--------------------------------\n"
        f"[Supervisor] 已汇总 {len(state.get('results', []))} 个 Worker 的产出"
    )
    return {"final_article": final}


def build_manager_worker_graph():
    """构建 Manager-Worker 图。

    关键拓扑:
        START → manager → (Send 并行) → worker → supervisor → END
    worker 分支会并发执行，然后自动收敛到 supervisor。
    """
    workflow = StateGraph(MWState)

    workflow.add_node("manager", manager_node)
    workflow.add_node("worker", worker_node)
    workflow.add_node("supervisor", supervisor_node)

    workflow.add_edge(START, "manager")
    # 关键: 用条件边做动态分发！条件函数返回 Send 列表 → 分裂出并行分支
    workflow.add_conditional_edges("manager", route_to_workers, ["worker"])
    workflow.add_edge("worker", "supervisor")
    workflow.add_edge("supervisor", END)

    return workflow.compile()


def part2_mini_demo():
    """运行最小示例：主题「AI Agent 开发最佳实践」拆成 3 个 Worker 并行写。"""
    print("\n" + "=" * 66)
    print("Part 2: 最小可运行示例（模拟 LLM）")
    print("=" * 66)

    graph = build_manager_worker_graph()
    result = graph.invoke({"topic": "AI Agent 开发最佳实践", "tasks": [], "results": [], "final_article": ""})

    print("\n[Manager] 拆解出的子任务:")
    for t in result["tasks"]:
        print(f"  - {t['id']} | {t['section']} | {t['instruction']}")

    print("\n[Worker 并行产出]:")
    for r in result["results"]:
        print(f"  → {r}")

    print(f"\n[Supervisor 汇总]:\n{result['final_article']}")
    print("\n  → 观察: 3 个 Worker 各自独立完成自己的段落，最终被拼装成完整文章")


# ============================================================
# Part 3: 真实 LLM 接入 + 生产注意点
# ============================================================

def run_worker_with_llm(section: str, instruction: str) -> str:
    """把 execute_worker 换成真实 LLM 调用（Part 2 的升级版）。"""
    if LLM is None:
        return execute_worker(section, instruction)  # 降级
    response = LLM.invoke(
        f"{WORKER_PROFILES.get(section, '你是普通撰写员。')}\n任务: {instruction}\n直接输出内容。"
    )
    return f"[{section}] {response.content}"


def part3_real_llm():
    """真实 LLM 版本。"""
    print("\n" + "=" * 66)
    print("Part 3: 真实 LLM 接入")
    print("=" * 66)

    if LLM is None:
        print("\n[提示] 未配置 OPENAI_API_KEY，沿用模拟输出。")
        print("  配置 Key 后，只需把 worker_node 里的 execute_worker")
        print("  换成 run_worker_with_llm 即可获得真实效果。")
        print("\n生产注意点:")
    else:
        print("\n[已配置 LLM] 演示真实生成:")
        for section, instruction in [
            ("引言", "为「量子计算入门」写引言"),
            ("正文", "为「量子计算入门」写正文要点"),
            ("结论", "为「量子计算入门」写结论"),
        ]:
            print(f"  → {run_worker_with_llm(section, instruction)[:120]}")

    print("""
生产环境注意点 (重要!):
  1. 动态任务数: Manager 拆多少个子任务，就发多少个 Send → 天然支持
     任务量不确定的场景（不像固定节点数的流水线）
  2. 并行上限: 同时跑太多 Worker 会打爆 API 限流
     → 用 semaphore / 限流器控制并发度（类比: 线程池 maxPoolSize）
  3. 失败处理: 某个 Worker 挂掉，Supervisor 要能处理"缺块"的结果
     → 在 supervisor_node 里加缺失检查
  4. 上下文隔离: 每个 Send 分支是独立 state，不要共享大块数据
     → 类比: 微服务之间只传必要参数
  5. 结合 Checkpoint: 加 checkpointer 后，Manager 的拆解结果
     会被持久化 → 支持"拆解后人工审批再并行"的流程
""")


if __name__ == "__main__":
    part1_concepts()
    part2_mini_demo()
    part3_real_llm()

    print("\n" + "=" * 66)
    print("小结: Manager-Worker 三板斧")
    print("=" * 66)
    print("""
  1. Manager 节点返回 Send 列表 → 动态拆出 N 个并行分支
  2. Worker 节点处理单个子任务 → 结果用 Reducer 合并进全局 state
  3. Supervisor 节点收敛汇总 → 所有 Worker 完成后自动执行

  与 Checkpoint 结合 (week_03/day05_07):
    加 checkpointer 后, Manager 的拆解可被人工确认 → 
    "先拆解给我看，我点头后 5 个 Worker 再并行干活" —— 
    这是生产中最常见的人机协作模式!
    """)

# ---- 动手实验（Modify & Break）----
# 1. 在 manager_node 里拆 5 个子任务（如增加"例子""代码"段）→ 观察并行分支数变化
# 2. 给 worker_node 加 time.sleep 模拟慢 Worker → 验证 Supervisor 等所有 Worker
# 3. 让一个 Worker 故意抛异常 → 观察 Supervisor 如何处理缺块
# 4. 结合 week_03 checkpoint_tutorial.py: 加 MemorySaver 后, 用 thread_id 实现"拆解→审批→执行"
# 5. 对比: 同样的文章任务，用 day03_04 的顺序协作 vs 本文件的并行，谁快？
