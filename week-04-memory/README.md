# 第4周: Memory — Agent 的记忆系统

**学习目标:** 构建三层记忆架构，让 Agent 能"记住"对话、知识和用户偏好。

---

## 三层记忆架构

```
┌─────────────────────────────────────────────────┐
│                   Agent Memory                    │
├───────────────┬─────────────────┬────────────────┤
│  短期记忆      │   长期记忆       │   KV 记忆      │
│  (Summarizer) │   (RAG/ChromaDB) │   (SQLite)    │
├───────────────┼─────────────────┼────────────────┤
│ 存什么:        │ 存什么:           │ 存什么:         │
│ 对话历史       │ 概念和知识点      │ 用户画像/偏好   │
├───────────────┼─────────────────┼────────────────┤
│ 怎么存:        │ 怎么存:           │ 怎么存:         │
│ LLM 生成摘要   │ Embedding → 向量DB│ INSERT/UPDATE │
├───────────────┼─────────────────┼────────────────┤
│ 怎么取:        │ 怎么取:           │ 怎么取:         │
│ SystemMessage │ 语义搜索          │ 精确/keyword搜索│
├───────────────┼─────────────────┼────────────────┤
│ 生命周期:      │ 生命周期:         │ 生命周期:       │
│ 一次会话       │ 永久             │ 永久            │
└───────────────┴─────────────────┴────────────────┘
```

---

## 学习路径

```
day01-02: conversation_summarizer.py (Token 预算 + 摘要)
              │
day03-04: chroma_setup.py → rag_agent.py (向量检索)
              │
day05-07: kv_memory.py → study_buddy.py (三记忆集成)
```

---

## 文件说明

| 文件 | 内容 | 核心概念 |
|------|------|---------|
| `day01-02/conversation_summarizer.py` | Token 预算管理 + 对话摘要器 | 上下文窗口管理 |
| `day03-04/chroma_setup.py` | ChromaDB CRUD + 语义搜索 | 向量数据库基础 |
| `day03-04/rag_agent.py` | RAG Agent — 工具化知识检索 | 检索增强生成 |
| `day05-07/kv_memory.py` | SQLite KV 存储 + FTS 搜索 | 结构化记忆 |
| `day05-07/study_buddy.py` | 三记忆集成的学习助手 | 周末项目 |

---

## 快速开始

```bash
# 安装依赖
pip install chromadb sentence-transformers

# Day 1-2: 摘要器
python day01-02/conversation_summarizer.py

# Day 3-4: 向量数据库
python day03-04/chroma_setup.py
python day03-04/rag_agent.py

# Day 5-7: KV + 集成
python day05-07/kv_memory.py
python day05-07/study_buddy.py        # 需要 OPENAI_API_KEY
```

---

## 关键洞察

1. **三层互补而非替代:** 摘要适合对话连续性，RAG 适合开放域知识，KV 适合结构化事实。
2. **Token 预算 = 记忆的硬限制:** LLM 上下文窗口有限，必须有压缩/遗忘机制。
3. **Tool 化 = Agent 自主权:** 把检索/存储包装为 Tool，Agent 自己决定何时"回忆"。
4. **Embedding 质量决定检索质量:** 选对 embedding 模型比调参更重要。

---

## 复习检查

- [ ] 能画出三层记忆的分工图
- [ ] 理解 Token 预算管理和压缩时机
- [ ] 能执行 ChromaDB 的 CRUD 操作
- [ ] 能解释 RAG 的完整流程 (Embed → Store → Search → Augment → Generate)
- [ ] 能说出 FTS (全文搜索) 和向量搜索的区别
- [ ] 能在 Agent 中集成两种以上记忆系统
