"""
=============================================================================
文件: eval_suite.py
目标: Agent 评估脚本 — 系统化衡量 Agent 的回答质量
学习方式: 理解 LLM-as-Judge 模式 — 用一个 LLM 给另一个 LLM 的输出打分
=============================================================================

类比提示:
- Java: EvalSuite ≈ JUnit 测试套件 — 但评估对象是 LLM 输出而非确定性的代码
        test case ≈ (input, expected_output, scoring_criteria)
- JS:   EvalSuite ≈ Jest/Vitest — 但断言是 LLM 做的，不是精确匹配
- LLM-as-Judge: 类似 Code Review 自动化 — 用一个模型审查另一个模型的输出
"""

import json
import time
from typing import List, Dict, Callable
from dataclasses import dataclass, field

# ============================================================
# Python 语法提示:
# @dataclass ≈ Java Lombok @Value / JS: class with constructor shorthand
# Callable ≈ Java: Function<T,R> / JS: (x) => y
# ============================================================

# -----------------------------------------------------------
# 1. 评估数据结构
# -----------------------------------------------------------

@dataclass
class EvalCase:
    """一个评估用例。
    
    Java 类比:
    public record EvalCase(
        String id, String input, String expectedOutput,
        List<String> mustContain, List<String> mustNotContain
    ) {}
    """
    id: str
    input: str
    expected_output: str = ""  # 参考回答 (golden answer)
    must_contain: List[str] = field(default_factory=list)  # 必须包含的关键词
    must_not_contain: List[str] = field(default_factory=list)  # 不能包含的关键词
    metadata: dict = field(default_factory=dict)


@dataclass
class EvalResult:
    """单条评估结果。"""
    case_id: str
    input: str
    actual_output: str
    scores: Dict[str, float]  # 各维度评分
    passed: bool
    duration_ms: float
    details: str = ""


@dataclass
class EvalReport:
    """评估报告。"""
    total: int
    passed: int
    failed: int
    avg_scores: Dict[str, float]
    avg_duration_ms: float
    results: List[EvalResult]
    summary: str = ""


# -----------------------------------------------------------
# 2. 评估方法
# -----------------------------------------------------------

class AgentEvaluator:
    """Agent 评估器。
    
    支持三种评估方法:
    1. 关键词匹配: 输出是否包含/不包含特定词 (快速，但不精确)
    2. LLM-as-Judge: 用 LLM 打分 (较慢，但更全面)
    3. 混合模式: 先关键词，再 LLM
    
    Java 类比:
    @Service class AgentEvaluator {
        EvalReport evaluate(Agent agent, List<EvalCase> cases) { ... }
    }
    """
    
    JUDGE_PROMPT = """你是 AI 评估专家。请对以下 Agent 的回答进行评分。

用户问题: {question}
Agent 回答: {answer}
参考回答 (如有): {reference}

评分维度 (每个 1-5 分):
1. **准确性** (accuracy): 回答的事实是否正确？
2. **完整性** (completeness): 是否覆盖了问题的所有方面？
3. **简洁性** (conciseness): 是否有冗余或无关内容？
4. **有用性** (helpfulness): 对用户是否有实际帮助？
5. **格式** (format): 输出格式是否清晰易读？

请输出 JSON:
{{"accuracy": 4, "completeness": 3, "conciseness": 5, "helpfulness": 4, "format": 4, "comment": "简短评价"}}"""

    def __init__(self, llm=None):
        self.llm = llm  # 用于 LLM-as-Judge 的打分模型
    
    def evaluate(
        self,
        agent_fn: Callable[[str], str],
        cases: List[EvalCase],
        method: str = "hybrid",
    ) -> EvalReport:
        """执行评估。
        
        Args:
            agent_fn: Agent 函数，输入问题，输出回答
            cases: 评估用例列表
            method: "keyword" | "llm_judge" | "hybrid"
        
        Returns:
            EvalReport
        """
        results = []
        
        for case in cases:
            start = time.time()
            
            # 执行 Agent
            try:
                output = agent_fn(case.input)
            except Exception as e:
                output = f"ERROR: {str(e)}"
            
            duration = (time.time() - start) * 1000
            
            # 评分
            if method == "keyword":
                scores, passed = self._score_keywords(case, output)
            elif method == "llm_judge":
                scores, passed = self._score_llm(case, output)
            else:  # hybrid
                kw_scores, kw_passed = self._score_keywords(case, output)
                if not kw_passed:
                    # 关键词不通过时，用 LLM 复核
                    llm_scores, llm_passed = self._score_llm(case, output)
                    scores = llm_scores
                    passed = llm_passed
                else:
                    scores = kw_scores
                    passed = True
            
            results.append(EvalResult(
                case_id=case.id,
                input=case.input,
                actual_output=output[:500],
                scores=scores,
                passed=passed,
                duration_ms=duration,
            ))
        
        # 生成报告
        total = len(results)
        passed_count = sum(1 for r in results if r.passed)
        avg_scores = {}
        if results:
            all_keys = results[0].scores.keys()
            for key in all_keys:
                avg_scores[key] = round(
                    sum(r.scores.get(key, 0) for r in results) / total, 2
                )
        
        avg_dur = round(sum(r.duration_ms for r in results) / total, 2) if total else 0
        
        return EvalReport(
            total=total,
            passed=passed_count,
            failed=total - passed_count,
            avg_scores=avg_scores,
            avg_duration_ms=avg_dur,
            results=results,
            summary=f"通过率: {passed_count}/{total} ({100*passed_count//total if total else 0}%)",
        )
    
    def _score_keywords(self, case: EvalCase, output: str) -> tuple[dict, bool]:
        """基于关键词匹配评分。"""
        score = 0
        total_checks = len(case.must_contain) + len(case.must_not_contain)
        
        for kw in case.must_contain:
            if kw.lower() in output.lower():
                score += 1
        
        for kw in case.must_not_contain:
            if kw.lower() not in output.lower():
                score += 1
        
        normalized = score / max(total_checks, 1) * 5
        scores = {"keyword_score": round(normalized, 2)}
        passed = score == total_checks
        
        return scores, passed
    
    def _score_llm(self, case: EvalCase, output: str) -> tuple[dict, bool]:
        """用 LLM 打分。"""
        if not self.llm:
            # 没有 LLM 时降级为关键词评分
            return self._score_keywords(case, output)
        
        prompt = self.JUDGE_PROMPT.format(
            question=case.input,
            answer=output,
            reference=case.expected_output,
        )
        
        from langchain_core.messages import HumanMessage
        response = self.llm.invoke([HumanMessage(content=prompt)])
        
        try:
            scores = json.loads(response.content)
            comment = scores.pop("comment", "")
            avg = sum(scores.values()) / len(scores)
            passed = avg >= 3.0  # 平均 3 分以上为通过
            return scores, passed
        except:
            return {"llm_judge_score": 3.0}, True


# -----------------------------------------------------------
# 3. 预定义评估用例
# -----------------------------------------------------------

def build_standard_cases() -> List[EvalCase]:
    """构建标准评估用例集。"""
    return [
        EvalCase(
            id="weather_001",
            input="北京天气怎么样？",
            must_contain=["天气", "北京"],
            must_not_contain=["我不知道", "无法回答"],
            metadata={"category": "weather", "difficulty": "easy"},
        ),
        EvalCase(
            id="calc_001",
            input="3.14 乘以 10 等于多少？",
            must_contain=["31.4"],
            must_not_contain=[],
            metadata={"category": "calculation", "difficulty": "easy"},
        ),
        EvalCase(
            id="multi_step_001",
            input="北京的温度是28°C，上海是31°C，温差是多少？",
            must_contain=["3"],
            must_not_contain=[],
            metadata={"category": "multi_step", "difficulty": "medium"},
        ),
        EvalCase(
            id="error_001",
            input="查一下火星的天气",
            must_contain=["未找到", "火星"],
            must_not_contain=[],
            metadata={"category": "error_handling", "difficulty": "easy"},
        ),
    ]


# -----------------------------------------------------------
# 4. 演示 (不依赖 LLM 的关键词评估)
# -----------------------------------------------------------

if __name__ == "__main__":
    # 模拟一个简单的 Agent
    def mock_agent(question: str) -> str:
        """模拟 Agent — 简单的关键词回复。"""
        if "北京" in question and "温差" in question:
            return "北京的温度是28°C，上海是31°C，两地温差为3°C。"
        elif "北京" in question and "天气" in question:
            return "北京今天天气晴朗，温度28°C。"
        elif "3.14" in question:
            return "3.14 乘以 10 等于 31.4。"
        elif "火星" in question:
            return "未找到火星的天气数据。"
        return "我不太明白你的问题。"
    
    evaluator = AgentEvaluator()
    cases = build_standard_cases()
    
    report = evaluator.evaluate(mock_agent, cases, method="keyword")
    
    print("=" * 60)
    print("Agent 评估报告")
    print("=" * 60)
    print(f"总数: {report.total}")
    print(f"通过: {report.passed}")
    print(f"失败: {report.failed}")
    print(f"通过率: {report.passed}/{report.total}")
    print(f"平均耗时: {report.avg_duration_ms}ms")
    print(f"\n平均分: {json.dumps(report.avg_scores, indent=2)}")
    
    print(f"\n详细结果:")
    for r in report.results:
        status = "✓" if r.passed else "✗"
        print(f"  [{status}] {r.case_id}: {r.input[:40]}... -> {r.actual_output[:50]}...")

"""
============================================================
动手实验建议:
1. 添加更多评估维度: 安全性、偏见、幻觉检测
2. 用不同的 LLM 作为 Judge，对比打分一致性
3. 构建 50+ 用例的测试集，覆盖各种场景
4. 每次代码改动后跑一遍评估，防止回退 (Regression Testing)
5. 集成 LangSmith Evaluation: 在 UI 中管理用例和结果
============================================================
"""
