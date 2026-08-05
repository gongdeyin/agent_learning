"""
=============================================================================
文件: conversation_summarizer.py
目标: Token 预算管理 + 对话摘要器 — Agent 记忆的第一道防线
学习方式: 先用简化版理解 token 计数原理，再用 tiktoken 精确替换
=============================================================================

类比提示:
- Java: Token 预算 ≈ JVM 内存管理 — 当堆内存快满时触发 GC (摘要替代)
        对话摘要 ≈ 压缩算法 — 把冗余的历史压缩为核心要点
- JS:   Token 预算 ≈ 浏览器的 localStorage 配额管理
        摘要 ≈ 用 AI 做 lossy compression — 丢细节留要点
- 核心: LLM 上下文窗口有限 (gpt-4o-mini 128K tokens)，长对话必须做记忆压缩
"""

from typing import List, Dict, Optional
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek
from dotenv import load_dotenv
import os

# ============================================================
# Python 语法提示:
# @dataclass ≈ Java Lombok @Data / JS: class with constructor shorthand
# Optional[X] ≈ Java @Nullable X / TS: X | null
# 类型注解 (List[Dict]) ≈ Java: List<Map<String,Object>>
# ============================================================

# -----------------------------------------------------------
# 1. Token 计数器 (简化版, 可替换为 tiktoken)
#    Java 类比: TokenCounter utility class
#    JS 类比:   tokenCounter module
# -----------------------------------------------------------

class TokenCounter:
    """Token 计数器。先用简化估算，后续用 tiktoken 精确替换。
    
    动手实验: pip install tiktoken
    import tiktoken
    enc = tiktoken.encoding_for_model("gpt-4o-mini")
    return len(enc.encode(text))
    """
    
    # 粗略换算: 英文 ~4 字符/token, 中文 ~1.5 字符/token
    CHARS_PER_TOKEN_EN = 4
    CHARS_PER_TOKEN_CN = 1.5
    
    @staticmethod
    def count(text: str) -> int:
        """估算文本 token 数。"""
        cn = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        en = len(text) - cn
        return int(cn / TokenCounter.CHARS_PER_TOKEN_CN + en / TokenCounter.CHARS_PER_TOKEN_EN)
    
    @staticmethod
    def count_messages(messages: List[BaseMessage]) -> int:
        """计算消息列表总 token 数。
        
        Java 类比: messages.stream().mapToInt(TokenCounter::count).sum()
        JS 类比:   messages.reduce((sum, m) => sum + count(m.content), 0)
        """
        total = 0
        for msg in messages:
            content = getattr(msg, "content", "") or ""
            total += TokenCounter.count(str(content))
        return total


# -----------------------------------------------------------
# 2. 对话摘要器
#    Java 类比: ConversationCompressor — 压缩历史消息
# -----------------------------------------------------------

class ConversationSummarizer:
    """对话摘要器 — 管理 LLM 的上下文预算。
    
    策略:
    1. 每轮对话后检查总 token 数
    2. 超过阈值 (BUDGET) 时，用摘要替换最早的消息
    3. 保留最近 N 条原始消息，确保近期上下文不丢失
    
    Java 类比:
    class ConversationSummarizer {
        private int budget;
        private int keepRecent;
        private ChatOpenAI llm;
        
        List<Message> compress(List<Message> messages) { ... }
    }
    """
    
    # 默认预算: 8000 tokens (gpt-4o-mini 有 128K，但设保守值省成本)
    DEFAULT_BUDGET = 8000
    # 保留最近 6 条原始消息
    KEEP_RECENT = 6
    
    def __init__(
        self,
        llm: Optional[ChatDeepSeek] = None,
        token_budget: int = DEFAULT_BUDGET,
        keep_recent: int = KEEP_RECENT,
    ):
        self.llm = llm or ChatDeepSeek(
            model=os.getenv("DEEPSEEK_MODEL"),
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url=os.getenv("DEEPSEEK_BASE_URL"),
            temperature=0.1,
        ),

        self.token_budget = token_budget
        self.keep_recent = keep_recent
        self.counter = TokenCounter()
        self._summary: Optional[str] = None  # 累积摘要
    
    def compress(self, messages: List[BaseMessage]) -> List[BaseMessage]:
        """压缩消息列表，确保不超 token 预算。
        
        算法:
        1. 保留最近 keep_recent 条消息不动
        2. 把剩余消息压缩为一个摘要
        3. 拼接: [摘要] + [最近消息]
        
        Java 类比:
        List<Message> compress(List<Message> msgs) {
            var recent = msgs.subList(max(0, size - keepRecent), size);
            var old = msgs.subList(0, max(0, size - keepRecent));
            var summary = summarize(old);
            return concat(summary, recent);
        }
        """
        total_tokens = self.counter.count_messages(messages)
        
        # 没超预算，返回原列表
        if total_tokens <= self.token_budget:
            return messages
        
        # 分离最近消息和旧消息
        split_point = max(0, len(messages) - self.keep_recent)
        old_messages = messages[:split_point]
        recent_messages = messages[split_point:]
        
        # 对旧消息生成/更新摘要
        self._update_summary(old_messages)
        
        # 构建压缩后的消息列表: [摘要消息] + [最近消息]
        compressed = []
        if self._summary:
            compressed.append(
                SystemMessage(content=f"[对话历史摘要]\n{self._summary}")
            )
        compressed.extend(recent_messages)
        
        new_tokens = self.counter.count_messages(compressed)
        print(f"[内存管理] 压缩: {total_tokens}t → {new_tokens}t (节省 {total_tokens - new_tokens}t)")
        
        return compressed
    
    def _update_summary(self, old_messages: List[BaseMessage]):
        """更新累积摘要 — 把旧消息融合到已有摘要中。
        
        用 LLM 做增量摘要，而非每次重新摘要全部历史。
        """
        old_text = self._format_messages(old_messages)
        if not old_text.strip():
            return
        
        if self._summary:
            prompt = f"""以下是之前的对话摘要:
{self._summary}

请将以下新对话内容融合到上述摘要中，保持简洁:

{old_text}

更新后的摘要:"""
        else:
            prompt = f"""请用简洁的语言总结以下对话内容（保留关键信息如人名、数字、决策）:

{old_text}

摘要:"""
        print(f"[内存管理] 更新摘要: {prompt}")
        response = self.llm.invoke([HumanMessage(content=prompt)])
        self._summary = response.content
        print(f"大模型 更新摘要: {self._summary}")
    
    def _format_messages(self, messages: List[BaseMessage]) -> str:
        """将消息列表格式化为可读文本。"""
        lines = []
        for msg in messages:
            role = type(msg).__name__.replace("Message", "")
            content = getattr(msg, "content", "") or ""
            if content:
                lines.append(f"[{role}]: {content}")
        return "\n".join(lines)
    
    def get_summary(self) -> Optional[str]:
        """获取当前累积摘要。"""
        return self._summary


# -----------------------------------------------------------
# 3. 演示
# -----------------------------------------------------------

def demo():
    """演示对话摘要器的工作流程。
    
    动手实验: 改 DEFAULT_BUDGET 为更小的值 (如 200)，观察更早触发压缩
    """
    print("=" * 60)
    print("对话摘要器演示")
    print("=" * 60)
    load_dotenv()
    summarizer = ConversationSummarizer(token_budget=500)  # 设小预算便于演示
    
    # 模拟一段长对话
    conversation = [
        HumanMessage(content="你好！我想学习 Python。请推荐一些学习资源。" * 3),
        AIMessage(content="当然！以下是 Python 学习资源推荐：1. 官方文档...2. Real Python 教程...3. LeetCode 练习..." * 3),
        HumanMessage(content="我对机器学习特别感兴趣，有什么专门的路线吗？" * 3),
        AIMessage(content="机器学习路线：1. 数学基础（线代、概率论）2. Python 数据处理（numpy/pandas）3. 经典算法..." * 3),
        HumanMessage(content="我还想了解深度学习，特别是 Transformer 架构。" * 2),
        AIMessage(content="Transformer 是当前最流行的架构。核心组件包括 Self-Attention、Multi-Head Attention..." * 2),
    ]
    
    original_tokens = TokenCounter.count_messages(conversation)
    print(f"原始 token 数: {original_tokens}")
    
    # 压缩
    compressed = summarizer.compress(conversation)
    compressed_tokens = TokenCounter.count_messages(compressed)
    
    print(f"\n压缩后消息数: {len(compressed)} (原始: {len(conversation)})")
    print(f"压缩后 token 数: {compressed_tokens}")
    print(f"\n累积摘要:\n{summarizer.get_summary()}")


if __name__ == "__main__":
    demo()

"""
============================================================
动手实验建议:
1. pip install tiktoken 并替换 TokenCounter.count() 为精确实现
2. 添加滑动窗口策略: 保留最近 N 条 + 每隔 M 条保留一条 (而不是全压缩)
3. 实现分层压缩: 先压缩成"要点"，再压缩成"主题"，再压缩成"总结"
4. 为 compress() 添加 max_iterations 防止死循环
5. 对比: 压缩前和压缩后的对话质量 (问同一个问题，看回答是否仍然准确)
============================================================
"""
