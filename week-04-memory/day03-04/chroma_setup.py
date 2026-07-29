"""
=============================================================================
文件: chroma_setup.py
目标: ChromaDB 初始化 + CRUD 操作 — Agent 的长期记忆数据库
学习方式: 从零开始建一个向量数据库，理解 embedding → 存储 → 检索 全流程
=============================================================================

类比提示:
- Java: ChromaDB ≈ JPA/Hibernate ORM — 但存的是向量而非表格
        Collection ≈ Table/Entity
        add() ≈ repository.save() / INSERT
        query() ≈ repository.findBySimilarity() / SELECT ... ORDER BY similarity
- JS:   ChromaDB ≈ MongoDB/Mongoose — 文档数据库，但按语义相似度检索
        embedding ≈ 传统数据库的 index — 让机器能"理解"文本含义
- 核心区别: 传统 DB 按精确匹配查询，向量 DB 按语义相似度查询
"""

import os
import hashlib
import chromadb
from chromadb.config import Settings
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings

# ============================================================
# Python 语法提示:
# chromadb.Client() ≈ Java: EntityManagerFactory
# client.get_or_create_collection() ≈ Java: emf.createEntityManager()
# collection.add() ≈ Java: repository.saveAll()
# collection.query() ≈ Java: repository.findByEmbeddingSimilarity()
# ============================================================

# -----------------------------------------------------------
# 1. 初始化 ChromaDB 客户端
#    Java 类比: 
#    var settings = new Settings(persistDirectory="./chroma_db");
#    var client = ChromaClient.create(settings);
# -----------------------------------------------------------

# 持久化模式 — 数据存在磁盘上
PERSIST_DIR = "./chroma_db"

client = chromadb.PersistentClient(
    path=PERSIST_DIR,
    settings=Settings(
        anonymized_telemetry=False,  # 不上报遥测数据
    ),
)

print(f"ChromaDB 已初始化，数据目录: {os.path.abspath(PERSIST_DIR)}")

# -----------------------------------------------------------
# 2. Embedding 函数 — 将文本转为向量
#    文本 "你好" → 384维向量 [0.123, -0.456, 0.789, ...]
#    语义相近的文本 → 向量在空间中距离近 (余弦相似度高)
# -----------------------------------------------------------
#
# 这里用了一个完全离线的自定义 embedding，无需下载任何模型
# 原理：对文本分词 → 每个词 hash 到 384 维向量 → 叠加归一化
# 相同词贡献相同向量 → 文本越相似，向量越接近
#
# 生产环境可换成以下方案（都需要网络下载模型）：
# 方案 A: SentenceTransformers (本地运行，推荐)
#   from chromadb.utils import embedding_functions
#   embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
#       model_name="all-MiniLM-L6-v2"
#   )
# 方案 B: OpenAI (云端，需要 API key)
#   embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
#       api_key=os.getenv("OPENAI_API_KEY"),
#       model_name="text-embedding-3-small"
#   )
# -----------------------------------------------------------

class OfflineEmbedding(EmbeddingFunction):
    """完全离线的自定义 embedding 函数。
    
    不依赖任何外部模型下载，适合离线环境或教学演示。
    通过字符级 n-gram hash 将文本映射到 384 维向量空间。
    """
    
    def __init__(self, dim: int = 384):
        self.dim = dim
    
    def _text_to_vec(self, text: str) -> list[float]:
        """将单段文本转为向量"""
        vec = [0.0] * self.dim
        # 对 2-gram（双字符组合）做 hash，让相似文本产生相似向量
        for i in range(len(text) - 1):
            bigram = text[i:i+2]
            h = int(hashlib.md5(bigram.encode()).hexdigest()[:8], 16)
            idx = h % self.dim
            vec[idx] += 1.0
        # 归一化，避免长文本天然得分更高
        norm = max(sum(v * v for v in vec) ** 0.5, 1e-10)
        return [v / norm for v in vec]
    
    def __call__(self, input: Documents) -> Embeddings:
        """批量文本 → 批量向量"""
        return [self._text_to_vec(doc) for doc in input]

embedding_fn = OfflineEmbedding(dim=384)
print(f"使用离线 Embedding (384维, 无网络依赖)")

# -----------------------------------------------------------
# 3. 创建 Collection — 类比关系型 DB 的 Table
#    Java 类比: CREATE TABLE knowledge_base (id TEXT, content TEXT, metadata JSON, embedding VECTOR(384))
# -----------------------------------------------------------

COLLECTION_NAME = "agent_knowledge"

# get_or_create: 如果存在就复用，否则新建
collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    embedding_function=embedding_fn,
    metadata={"description": "Agent 的知识库，存储学习资料、文档片段等"},
)

print(f"Collection '{COLLECTION_NAME}' 已就绪")

# -----------------------------------------------------------
# 4. CRUD 操作演示
# -----------------------------------------------------------

def demo_crud():
    """演示 ChromaDB 的基本操作。
    
    动手实验: 逐个运行这些操作，用 print 验证结果
    """
    
    # === CREATE: 添加文档 ===
    print("\n" + "=" * 60)
    print("4.1 添加文档 (CREATE)")
    print("=" * 60)
    
    documents = [
        "LangGraph 是 LangChain 的图编排框架，用于构建有状态的 Agent 工作流。",
        "ChromaDB 是一个开源的向量数据库，专为 AI 应用设计，支持语义搜索。",
        "Agent 的记忆系统包括短期记忆（对话历史）、长期记忆（向量检索）和 KV 存储。",
        "Python 的 asyncio 库提供了异步编程支持，使用 async/await 语法。",
    ]
    
    metadatas = [
        {"topic": "LangGraph", "type": "framework", "week": 3},
        {"topic": "ChromaDB", "type": "database", "week": 4},
        {"topic": "Memory", "type": "concept", "week": 4},
        {"topic": "Python", "type": "language", "week": 1},
    ]
    
    ids = ["doc_1", "doc_2", "doc_3", "doc_4"]
    
    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids,
    )
    print(f"已添加 {len(documents)} 个文档")
    
    # === READ: 查询文档数量 ===
    print("\n" + "=" * 60)
    print("4.2 查询统计 (READ)")
    print("=" * 60)
    count = collection.count()
    print(f"Collection 中文档总数: {count}")
    
    # === READ: 按 ID 获取 ===
    print("\n按 ID 获取文档:")
    result = collection.get(ids=["doc_1"])
    print(f"  ID: {result['ids'][0]}")
    print(f"  内容: {result['documents'][0][:50]}...")
    print(f"  元数据: {result['metadatas'][0]}")
    
    # === SEARCH: 语义搜索 ===
    print("\n" + "=" * 60)
    print("4.3 语义搜索 (核心功能!)")
    print("=" * 60)
    
    queries = [
        "如何构建 Agent 的工作流程？",
        "什么样的数据库适合存储 AI 知识？",
        "如何处理异步任务？",
    ]
    
    for query in queries:
        results = collection.query(
            query_texts=[query],
            n_results=2,  # 返回相似度最高的 2 个结果
        )
        
        print(f"\n查询: '{query}'")
        for i, (doc_id, doc, distance) in enumerate(zip(
            results["ids"][0],
            results["documents"][0],
            results["distances"][0],
        )):
            print(f"  #{i+1} [{doc_id}] (距离={distance:.4f}): {doc[:60]}...")
    
    # === UPDATE: 更新文档 ===
    print("\n" + "=" * 60)
    print("4.4 更新文档 (UPDATE)")
    print("=" * 60)
    collection.update(
        ids=["doc_4"],
        documents=["Python 的 asyncio 库提供了异步编程支持，使用 async/await 语法。适合处理 I/O 密集型任务。"],
    )
    updated = collection.get(ids=["doc_4"])
    print(f"更新后: {updated['documents'][0][:60]}...")
    
    # === DELETE: 带过滤的删除 ===
    print("\n" + "=" * 60)
    print("4.5 按条件删除 (DELETE)")
    print("=" * 60)
    
    # 先看看有哪些 topic
    all_metadatas = collection.get()["metadatas"]
    print(f"删除前文档数: {collection.count()}")
    
    # 删除特定 topic 的文档
    # collection.delete(where={"topic": "Python"})
    # print(f"删除 Python 相关文档后: {collection.count()}")
    print("(删除操作已注释，取消注释以测试)")


# -----------------------------------------------------------
# 5. 高级查询: 带元数据过滤
# -----------------------------------------------------------

def demo_filtered_search():
    """演示带元数据过滤的语义搜索。
    
    Java 类比:
    SELECT * FROM knowledge_base 
    WHERE topic = 'LangGraph' 
    ORDER BY cosine_similarity(embedding, query_embedding) DESC 
    LIMIT 3
    """
    print("\n" + "=" * 60)
    print("5. 带过滤的语义搜索")
    print("=" * 60)
    
    results = collection.query(
        query_texts=["Agent 编排框架"],
        n_results=3,
        where={"week": 3},  # 只搜索第3周的内容
        # where={"topic": {"$in": ["LangGraph", "Memory"]}},  # 支持复杂过滤
    )
    
    print("筛选条件: week=3")
    for doc_id, doc, meta in zip(
        results["ids"][0],
        results["documents"][0],
        results["metadatas"][0],
    ):
        print(f"  [{doc_id}] topic={meta['topic']}: {doc[:60]}...")


# -----------------------------------------------------------
# 6. 清理 (可选)
# -----------------------------------------------------------

def cleanup():
    """删除 collection (慎用!)。
    
    Java 类比: DROP TABLE knowledge_base
    """
    # client.delete_collection(COLLECTION_NAME)
    print("清理函数已注释，取消注释以删除 collection")


if __name__ == "__main__":
    demo_crud()
    demo_filtered_search()

"""
============================================================
动手实验建议:
1. 换用 OpenAIEmbeddingFunction (需要 API key) 对比搜索质量
2. 添加 100+ 条文档，观察大规模下的检索性能
3. 尝试不同的 embedding 模型: all-mpnet-base-v2 (更好但更重)
4. 实现 hybrid search: 向量相似度 + 关键词 BM25 混合打分
5. 用 where 过滤实现"只查最近一周的知识"
6. 对比: 相同查询在传统 SQL LIKE 和向量搜索下的结果差异
============================================================
"""
