"""
=============================================================================
文件: planner_node.py
目标: Planner 节点的实现 — 接收目标，输出 JSON 步骤计划
学习方式: 理解结构化提示工程 (Prompt Engineering for Structured Output)
=============================================================================

类比提示:
- Java: Planner ≈ Strategy 模式的 Strategy 定义者 — 先决定"怎么做"，再执行
        Planner 输出 ≈ Project Plan (JSON schedule) → Executor 按计划执行
- JS:   Planner ≈ task planner in a build system (e.g., Gulp pipeline)
        输出 JSON 步骤 ≈ 生成一个 task queue，Executor 逐个消费
- 核心区别: 普通 Agent 是"边想边做" (ReAct)，Plan-and-Execute 是"先想后做"
        ReAct:  Thought→Action→Obs→Thought→Action→Obs (交错)
        P&E:    Plan(步骤1,2,3) → Execute(1)→Execute(2)→Execute(3) (分离)
"""

import json
import os
from typing import List, Dict
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.pydantic_v1 import BaseModel, Field

# ============================================================
# Python 语法提示:
# Pydantic BaseModel ≈ Java @Entity / JS: Zod schema
# JsonOutputParser ≈ Java: Jackson ObjectMapper / JS: JSON.parse + validation
# pydantic Field(description="...") ≈ Java: @Schema(description="...")
# ============================================================

# -----------------------------------------------------------
# 1. 定义计划的数据结构
#    Java 类比: POJO/DTO 类
#    JS 类比:   TypeScript interface
# -----------------------------------------------------------

class PlanStep(BaseModel):
    """计划中的一个步骤。
    
    Java 类比:
    public record PlanStep(
        int stepNumber,
        String action,
        String tool,
        String toolInput,
        String expectedOutcome
    ) {}
    """
    step_number: int = Field(description="步骤序号，从 1 开始")
    action: str = Field(description="这一步骤要做什么（用简短中文描述）")
    tool: str = Field(description="需要调用的工具名称，如果是纯推理则为 'none'")
    tool_input: str = Field(description="传给工具的参数，如果是纯推理则为空字符串")
    expected_outcome: str = Field(description="预期这一步会得到什么结果")


class Plan(BaseModel):
    """完整的执行计划。
    
    Java 类比:
    public record Plan(
        String goal,
        List<PlanStep> steps,
        String reasoning
    ) {}
    """
    goal: str = Field(description="用户的目标，用一句话概括")
    steps: List[PlanStep] = Field(description="执行步骤列表")
    reasoning: str = Field(description="制定这个计划的理由（为什么这样安排步骤）")


# -----------------------------------------------------------
# 2. Planner 节点核心
#    Java 类比: @Service class PlannerService { Plan createPlan(String goal) { ... } }
# -----------------------------------------------------------

class PlannerNode:
    """Planner 节点: 接收目标，生成结构化的执行计划。
    
    设计原理:
    - 用结构化输出 (JSON) 而非自由文本，方便 Executor 解析
    - 用 Pydantic schema 约束 LLM 输出格式
    - 计划包含 reasoning 字段，让计划可解释
    
    Java 类比:
    public class PlannerNode {
        private ChatOpenAI llm;
        private JsonOutputParser<Plan> parser;
        
        public Plan plan(String goal) {
            String prompt = buildPrompt(goal);
            String response = llm.invoke(prompt);
            return parser.parse(response);
        }
    }
    """
    
    PLANNER_SYSTEM_PROMPT = """你是一个专业的任务规划师。你的职责是为给定的目标制定清晰、可执行的步骤计划。

## 规则
1. 分析目标，分解为 3-7 个具体步骤
2. 每个步骤应该是一个独立的、可执行的动作
3. 优先使用可用的工具来完成步骤
4. 纯推理/总结类步骤不需要工具 (tool="none")
5. 步骤之间要有逻辑依赖关系（前一步的输出是后一步的输入）

## 可用工具
{available_tools}

## 输出格式
严格按照 JSON schema 输出，不要添加任何解释文字。"""
    
    def __init__(self, llm: ChatOpenAI = None, available_tools: List[str] = None):
        self.llm = llm or ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            api_key=os.getenv("OPENAI_API_KEY"),
        )
        self.available_tools = available_tools or ["web_search", "calculate", "get_weather"]
        self.parser = JsonOutputParser(pydantic_object=Plan)
    
    def plan(self, goal: str, context: str = "") -> Plan:
        """生成执行计划。
        
        Args:
            goal: 用户的目标
            context: 可选的上下文信息 (如之前的执行结果)
        
        Returns:
            Plan 对象
        """
        # 构建工具描述
        tools_desc = "\n".join(f"- {t}" for t in self.available_tools)
        
        system_msg = self.PLANNER_SYSTEM_PROMPT.format(available_tools=tools_desc)
        
        user_msg = f"目标: {goal}"
        if context:
            user_msg += f"\n\n上下文信息:\n{context}"
        
        format_instructions = self.parser.get_format_instructions()
        
        messages = [
            SystemMessage(content=system_msg),
            HumanMessage(content=f"{user_msg}\n\n{format_instructions}"),
        ]
        
        response = self.llm.invoke(messages)
        
        try:
            plan_dict = self.parser.parse(response.content)
            return Plan(**plan_dict)
        except Exception as e:
            # 解析失败时返回一个降级计划
            print(f"[Planner] JSON 解析失败: {e}，使用降级计划")
            return Plan(
                goal=goal,
                steps=[
                    PlanStep(
                        step_number=1,
                        action=f"直接处理目标: {goal}",
                        tool="none",
                        tool_input="",
                        expected_outcome="完成任务",
                    )
                ],
                reasoning="JSON 解析失败，使用默认单步计划",
            )
    
    def format_plan_for_display(self, plan: Plan) -> str:
        """格式化计划为可读文本（用于给 Executor 看）。"""
        lines = [
            f"## 目标: {plan.goal}",
            f"## 计划理由: {plan.reasoning}",
            f"## 执行步骤:",
        ]
        for step in plan.steps:
            tool_info = f" → 工具: {step.tool}({step.tool_input})" if step.tool != "none" else ""
            lines.append(
                f"  {step.step_number}. {step.action}{tool_info}"
            )
            lines.append(f"     预期结果: {step.expected_outcome}")
        return "\n".join(lines)
    
    def plan_to_state_update(self, plan: Plan) -> dict:
        """将计划转为状态更新（用于 LangGraph 的节点返回）。"""
        return {
            "plan": plan.dict(),
            "current_step": 0,
            "execution_results": [],
            "plan_display": self.format_plan_for_display(plan),
        }


# -----------------------------------------------------------
# 3. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    planner = PlannerNode()
    
    test_goals = [
        "分析北京和上海的天气差异，并计算两地平均温差",
        "研究最近 AI Agent 领域的发展趋势",
        "帮我规划一个周末的上海一日游",
    ]
    
    for goal in test_goals:
        print("=" * 70)
        print(f"目标: {goal}")
        print("=" * 70)
        
        plan = planner.plan(goal)
        print(planner.format_plan_for_display(plan))
        print(f"\nJSON 计划:\n{json.dumps(plan.dict(), ensure_ascii=False, indent=2)[:500]}...\n")

"""
============================================================
动手实验建议:
1. 修改 PLANNER_SYSTEM_PROMPT，加入"最多 5 步"的限制
2. 在 plan() 中添加 plan revision 逻辑: 执行失败后重新规划
3. 用不同的 LLM (gpt-4o vs gpt-4o-mini) 对比计划质量
4. 添加 plan validation: 检查步骤是否合理 (如步骤间的依赖关系)
5. 实现 plan caching: 相似目标复用之前的计划模板
============================================================
"""
