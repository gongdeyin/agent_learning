"""
=============================================================================
文件: summarizer_node.py
目标: 总结节点的实现 — 将抓取的网页内容压缩后发给最终生成节点
学习方式: 理解 MapReduce 模式中的 Reduce 阶段，以及 Prompt Engineering 技巧
=============================================================================

类比提示:
- Java: Summarizer ≈ Stream.reduce() 操作 — 把多条原始数据合并为一个摘要
        ≈ @Service class 的 summarize(List<Document>) 方法
- JS:   Summarizer ≈ Array.reduce() — 把数组折叠成单一值
        ≈ map → filter → join 链式处理
- 核心挑战: Token 限制 — 抓取的网页可能很长，要截断或分块处理
"""

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage

# ============================================================
# Python 语法提示:
# 列表推导式 [x for x in items if condition] 
#   ≈ Java: items.stream().filter(c -> condition).collect(toList())
#   ≈ JS:   items.filter(x => condition)
# ============================================================

# -----------------------------------------------------------
# 1. 消息提取辅助函数
#    Java 类比: utility class 的 static 方法
# -----------------------------------------------------------

def extract_content(messages: list) -> str:
    """从消息列表中提取所有文本内容。
    
    只提取有实际内容的文本消息 (AIMessage, ToolMessage)，
    跳过系统消息和空白内容。
    
    Java 类比: 
        messages.stream()
            .filter(m -> m.hasContent())
            .map(Message::getContent)
            .collect(Collectors.joining("\n---\n"))
    """
    parts = []
    for msg in messages:
        content = getattr(msg, "content", "")
        if content and isinstance(content, str) and len(content.strip()) > 10:
            # 跳过太短的片段（如简单的确认回复）
            parts.append(content)
    
    separator = "\n" + "-" * 40 + "\n"
    return separator.join(parts)


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    """估算文本的 token 数量（简化版）。
    
    精确计算应使用 tiktoken 库:
        import tiktoken
        enc = tiktoken.encoding_for_model(model)
        return len(enc.encode(text))
    
    Java 类比: text.length() / 4  ≈ 粗略 token 估计
    实际 token 数 ≈ 中文字数的 1.5 倍，英文单词数的 1.3 倍
    """
    # 简化估算: 英文约 4 字符/token，中文约 1 字符/token
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    other_chars = len(text) - chinese_chars
    return chinese_chars + other_chars // 4


def truncate_content(content: str, max_tokens: int = 3000) -> str:
    """截断过长内容，防止超出 LLM 上下文限制。
    
    Java 类比: StringUtils.truncate(content, maxTokens * 4)
    """
    tokens = count_tokens(content)
    if tokens <= max_tokens:
        return content
    
    # 按段落截断
    lines = content.split("\n")
    truncated = []
    current_tokens = 0
    
    for line in lines:
        line_tokens = count_tokens(line)
        if current_tokens + line_tokens > max_tokens:
            truncated.append(f"\n... (内容已截断，共 {tokens} tokens，只保留前 {max_tokens} tokens)")
            break
        truncated.append(line)
        current_tokens += line_tokens
    
    return "\n".join(truncated)


# -----------------------------------------------------------
# 2. 总结 Prompt 模板
# -----------------------------------------------------------

SUMMARIZE_TEMPLATE = """你是一个专业的科技新闻编辑。请根据以下收集的信息，撰写一份科技新闻总结报告。

要求:
1. 按重要性排序，列出 Top 3-5 条新闻
2. 每条包含:
   - **标题**: 概括性标题
   - **核心要点**: 1-2 句话总结
   - **关键数据**: 重要的数字、百分比、日期等
3. 最后给出**综合趋势分析**: 这些新闻反映了什么行业趋势?

格式: 使用 Markdown，一级标题用 #，二级标题用 ##

收集的原始信息:
---
{collected_info}
---

请开始撰写报告。"""


# -----------------------------------------------------------
# 3. Summarizer 节点主函数
# -----------------------------------------------------------

def summarize(state: dict, llm) -> dict:
    """Summarizer 节点: 压缩所有收集到的信息生成最终报告。
    
    这是 MapReduce 模式中的 Reduce 阶段:
    - Map:  agent 分布式搜索/抓取 (通过 tools 节点)
    - Reduce: summarizer 汇总压缩
    
    Java 类比:
    public Report reduce(List<Document> collectedDocs) {
        String combined = docs.stream()
            .map(Document::text)
            .collect(Collectors.joining("\n---\n"));
        return llm.summarize(combined);
    }
    
    Args:
        state: AgentState，包含所有历史消息
        llm: ChatOpenAI 实例
    
    Returns:
        包含总结消息的状态更新 dict
    """
    messages = state.get("messages", [])
    
    # Step 1: 提取所有有效文本
    collected_info = extract_content(messages)
    
    # Step 2: 截断过长内容 (防止超过 token 限制)
    collected_info = truncate_content(collected_info, max_tokens=6000)
    
    # Step 3: 构造 prompt
    prompt = SUMMARIZE_TEMPLATE.format(collected_info=collected_info)
    
    # Step 4: 调用 LLM 生成总结
    response = llm.invoke([
        SystemMessage(content="你是一个专业的科技新闻编辑。"),
        HumanMessage(content=prompt),
    ])
    
    return {"messages": [response]}


# -----------------------------------------------------------
# 4. 独立测试 (不依赖 LangGraph)
# -----------------------------------------------------------

if __name__ == "__main__":
    # 模拟收集到的信息
    mock_collected_messages = [
        type('MockMsg', (), {
            'content': "OpenAI 发布 GPT-5，推理能力大幅提升。参数量达到 10 万亿，API 成本降低 60%。",
        })(),
        type('MockMsg', (), {
            'content': "Google DeepMind 推出 Gemini 3.0，MMLU 基准得分 92.3%，支持 100 万 token 上下文窗口。",
        })(),
        type('MockMsg', (), {
            'content': "Anthropic 发布 Claude 4，强调安全性，采用 Constitutional AI 框架。",
        })(),
    ]
    
    mock_state = {"messages": mock_collected_messages}
    
    # 提取内容测试
    print("=" * 60)
    print("提取的内容:")
    print("=" * 60)
    info = extract_content(mock_collected_messages)
    print(info)
    
    print(f"\n估算 token 数: {count_tokens(info)}")
    
    # 截断测试
    print("\n" + "=" * 60)
    print("截断测试 (max_tokens=30):")
    print("=" * 60)
    short = truncate_content(info, max_tokens=30)
    print(short)
    print(f"截断后 token 数: {count_tokens(short)}")
    
    # Prompt 测试
    print("\n" + "=" * 60)
    print("生成的 Prompt (前 500 字符):")
    print("=" * 60)
    prompt = SUMMARIZE_TEMPLATE.format(collected_info=info)
    print(prompt[:500])

"""
============================================================
动手实验建议:
1. 用 tiktoken 替换 count_tokens 的简化实现，获得精确 token 数
2. 实现分块总结 (chunked summarization): 长文本分成多个块分别总结，再合并
3. 添加多种总结风格: 学术风、新闻风、推文风
4. 修改 SUMMARIZE_TEMPLATE，加入 @用户指定的语言和长度要求
5. 为 extract_content 添加去重逻辑 — 相似内容只保留一份
============================================================
"""
