"""
=============================================================================
文件: local_logger.py
目标: 本地 JSON 日志系统 — 不依赖外部服务的 Agent 可观测性
学习方式: 实现一个轻量级的结构化日志，类似 LangSmith 的本地替代
=============================================================================

类比提示:
- Java: LocalLogger ≈ SLF4J + Logback 的 JSON 格式输出
        log_event ≈ 一条结构化的日志记录 (类似 logstash 格式)
- JS:   LocalLogger ≈ winston/pino logger with JSON format
- 与 LangSmith 的关系: LangSmith = 云端版，LocalLogger = 本地版
        本地日志适合开发调试，LangSmith 适合生产监控
"""

import json
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# ============================================================
# Python 语法提示:
# dataclass + asdict ≈ Java: Lombok @Value + Jackson ObjectMapper
# contextlib 上下文管理器 ≈ Java: try-with-resources
# ============================================================

LOG_DIR = Path("./agent_logs")
LOG_DIR.mkdir(exist_ok=True)

# -----------------------------------------------------------
# 1. 日志数据结构
# -----------------------------------------------------------

class AgentLogger:
    """Agent 本地日志系统。
    
    每条日志是一个 JSON 对象，包含:
    - trace_id: 追踪 ID (一次用户请求)
    - span_id: 步骤 ID (一次 LLM 调用或工具调用)
    - event_type: 事件类型 (llm_call, tool_call, node_start, node_end, error)
    - timestamp: ISO 8601 时间戳
    - data: 事件数据 (prompt, response, tool input/output 等)
    
    Java 类比:
    @Entity class LogEntry {
        String traceId;
        String spanId;
        EventType eventType;
        Instant timestamp;
        Map<String, Object> data;
    }
    """
    
    def __init__(self, session_name: str = None):
        self.session_name = session_name or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = LOG_DIR / f"agent_{self.session_name}.jsonl"
        self._current_trace_id: Optional[str] = None
        print(f"[Logger] 日志文件: {self.log_file}")
    
    def new_trace(self, user_input: str) -> str:
        """开始新的追踪 (一次用户交互)。
        
        Returns:
            trace_id
        """
        self._current_trace_id = str(uuid.uuid4())[:8]
        self._log("trace_start", {"input": user_input})
        return self._current_trace_id
    
    def log_llm_call(
        self,
        model: str,
        messages: list,
        response: str,
        token_usage: dict = None,
        duration_ms: float = 0,
    ):
        """记录 LLM 调用。"""
        self._log("llm_call", {
            "model": model,
            "messages_count": len(messages),
            "messages_summary": [{"role": type(m).__name__, "len": len(getattr(m, "content", "") or "")} for m in messages],
            "response_preview": (response or "")[:200],
            "token_usage": token_usage or {},
            "duration_ms": round(duration_ms, 2),
        })
    
    def log_tool_call(self, tool_name: str, input_data: Any, output_data: Any, duration_ms: float = 0):
        """记录工具调用。"""
        self._log("tool_call", {
            "tool": tool_name,
            "input": str(input_data)[:200],
            "output": str(output_data)[:200],
            "duration_ms": round(duration_ms, 2),
        })
    
    def log_node(self, node_name: str, event: str, state_keys: list = None):
        """记录图节点事件 (start/end)。"""
        self._log(f"node_{event}", {
            "node": node_name,
            "state_keys": state_keys or [],
        })
    
    def log_error(self, error: Exception, context: dict = None):
        """记录错误。"""
        self._log("error", {
            "error_type": type(error).__name__,
            "error_message": str(error)[:500],
            "context": context or {},
        })
    
    def log_metric(self, name: str, value: float, tags: dict = None):
        """记录指标。"""
        self._log("metric", {
            "name": name,
            "value": value,
            "tags": tags or {},
        })
    
    def _log(self, event_type: str, data: dict):
        """写入一条日志。"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "trace_id": self._current_trace_id or "no-trace",
            "span_id": str(uuid.uuid4())[:8],
            "event_type": event_type,
            "data": data,
        }
        
        with open(self.log_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# -----------------------------------------------------------
# 2. 带装饰器的便捷 API
#    Java 类比: @Around + @LogExecutionTime
#    JS 类比:   decorator that wraps function with timing
# -----------------------------------------------------------

def log_execution(logger: AgentLogger, event_type: str = "function_call"):
    """装饰器: 自动记录函数执行时间和结果。"""
    import functools
    
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                duration = (time.time() - start) * 1000
                logger._log(event_type, {
                    "function": func.__name__,
                    "args": str(args)[:100],
                    "kwargs": str(kwargs)[:100],
                    "result_preview": str(result)[:200],
                    "duration_ms": round(duration, 2),
                    "status": "success",
                })
                return result
            except Exception as e:
                duration = (time.time() - start) * 1000
                logger._log(event_type, {
                    "function": func.__name__,
                    "error": str(e),
                    "duration_ms": round(duration, 2),
                    "status": "error",
                })
                raise
        return wrapper
    return decorator


# -----------------------------------------------------------
# 3. 日志查询工具
# -----------------------------------------------------------

class LogReader:
    """读取和分析日志文件。
    
    Java 类比: LogAnalyzer utility class
    """
    
    @staticmethod
    def read_trace(log_file: Path, trace_id: str) -> list[dict]:
        """读取指定 trace 的所有日志。"""
        entries = []
        with open(log_file) as f:
            for line in f:
                entry = json.loads(line)
                if entry["trace_id"] == trace_id:
                    entries.append(entry)
        return entries
    
    @staticmethod
    def summary(log_file: Path) -> dict:
        """日志摘要统计。"""
        stats = {"total": 0, "by_type": {}, "errors": 0, "avg_duration_ms": 0}
        durations = []
        
        with open(log_file) as f:
            for line in f:
                entry = json.loads(line)
                stats["total"] += 1
                etype = entry["event_type"]
                stats["by_type"][etype] = stats["by_type"].get(etype, 0) + 1
                
                if etype == "error":
                    stats["errors"] += 1
                
                dur = entry.get("data", {}).get("duration_ms", 0)
                if dur:
                    durations.append(dur)
        
        if durations:
            stats["avg_duration_ms"] = round(sum(durations) / len(durations), 2)
        
        return stats


# -----------------------------------------------------------
# 4. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    # 初始化日志
    logger = AgentLogger("demo")
    
    # 模拟一次 Agent 请求
    trace_id = logger.new_trace("北京天气怎么样？")
    
    logger.log_node("agent", "start", ["messages"])
    logger.log_llm_call(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "北京天气？"}],
        response="我需要调用 get_weather 工具",
        token_usage={"prompt_tokens": 50, "completion_tokens": 20},
        duration_ms=350.5,
    )
    logger.log_tool_call("get_weather", {"location": "北京"}, "28°C 晴", duration_ms=5.2)
    logger.log_llm_call(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "北京天气？"}, {"role": "tool", "content": "28°C"}],
        response="北京今天28°C，晴天。",
        token_usage={"prompt_tokens": 80, "completion_tokens": 15},
        duration_ms=280.3,
    )
    logger.log_node("agent", "end", ["messages"])
    
    logger.log_metric("total_tokens", 165, {"model": "gpt-4o-mini"})
    logger.log_metric("total_duration_ms", 636, {})
    
    # 读取和分析
    reader = LogReader()
    stats = reader.summary(logger.log_file)
    
    print(f"\n日志摘要: {json.dumps(stats, indent=2)}")
    print(f"\n日志文件: {logger.log_file}")

"""
============================================================
动手实验建议:
1. 将 local_logger 集成到 basic_graph.py 的每个节点中
2. 添加日志轮转 (按天/按大小分割日志文件)
3. 实现简单的日志查询 CLI: python local_logger.py --trace-id xxx
4. 添加可视化: 用 matplotlib 画 token 用量趋势图
5. 对比: 本地日志 vs LangSmith 的差异和适用场景
============================================================
"""
