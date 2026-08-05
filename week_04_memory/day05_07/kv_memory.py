"""
=============================================================================
文件: kv_memory.py
目标: SQLite 实现的 Key-Value 记忆系统 — save_memory + search_memory 工具
学习方式: 理解结构化记忆（键值对）与向量记忆（RAG）的互补关系
=============================================================================

类比提示:
- Java: KV Memory ≈ java.util.Map 的持久化版 — Properties 文件/Redis
        save_memory ≈ map.put(key, value) + 持久化
        search_memory ≈ map.entrySet().stream().filter(...)
- JS:   KV Memory ≈ localStorage API 的加强版
        ≈ Redis client: set(key, value) / get(key) / keys(pattern)
- 三种记忆的关系:
        KV 记忆:  精确匹配 (key="user_name" → "张三")   — 类似 HashMap
        向量记忆: 语义匹配 (query="姓名" → "张三")      — 类似 Embedding Search
        摘要记忆: 时间压缩 (对话历史 → 摘要)             — 类似 Compression
"""

import sqlite3
import json
import os
from datetime import datetime
from langchain.tools import tool

# ============================================================
# Python 语法提示:
# sqlite3.connect() ≈ Java: DriverManager.getConnection("jdbc:sqlite:...")
# cursor.execute() ≈ Java: PreparedStatement.execute()
# conn.commit() ≈ Java: connection.commit()
# 上下文管理器 with conn: ≈ Java: try-with-resources
# ============================================================

DB_PATH = "./agent_memory.db"

# -----------------------------------------------------------
# 1. SQLite 数据库初始化
#    Java 类比: @Configuration + DataSource bean + schema.sql
#    JS 类比:   better-sqlite3 的 db.exec(CREATE TABLE ...)
# -----------------------------------------------------------

def init_db():
    """初始化数据库表结构。
    
    Java 类比:
    CREATE TABLE kv_memory (
        id INTEGER PRIMARY KEY AUTO_INCREMENT,
        key TEXT NOT NULL,
        value TEXT NOT NULL,
        category TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(key, category)
    );
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kv_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(key, category)
            )
        """)
        
        # 全文搜索索引 — 支持 LIKE 和 FTS
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS kv_memory_fts 
            USING fts5(key, value, category, content='kv_memory', content_rowid='id')
        """)
        
        # 触发器: 插入时自动同步 FTS 索引
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS kv_memory_ai AFTER INSERT ON kv_memory BEGIN
                INSERT INTO kv_memory_fts(rowid, key, value, category) 
                VALUES (new.id, new.key, new.value, new.category);
            END
        """)
        
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS kv_memory_ad AFTER DELETE ON kv_memory BEGIN
                INSERT INTO kv_memory_fts(kv_memory_fts, rowid, key, value, category) 
                VALUES ('delete', old.id, old.key, old.value, old.category);
            END
        """)
        
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS kv_memory_au AFTER UPDATE ON kv_memory BEGIN
                INSERT INTO kv_memory_fts(kv_memory_fts, rowid, key, value, category) 
                VALUES ('delete', old.id, old.key, old.value, old.category);
                INSERT INTO kv_memory_fts(rowid, key, value, category) 
                VALUES (new.id, new.key, new.value, new.category);
            END
        """)
    
    print(f"KV 记忆数据库已初始化: {os.path.abspath(DB_PATH)}")


# -----------------------------------------------------------
# 2. KV 记忆核心操作
# -----------------------------------------------------------

class KVMemoryStore:
    """Key-Value 记忆存储。
    
    Java 类比: @Repository class KVMemoryRepository
    JS 类比:   class KVMemoryStore { ... }
    """
    
    @staticmethod
    def save(key: str, value: str, category: str = "general") -> str:
        """保存键值对（存在则更新）。"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                INSERT INTO kv_memory (key, value, category, updated_at) 
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key, category) DO UPDATE SET 
                    value = excluded.value,
                    updated_at = excluded.updated_at
            """, (key, value, category, datetime.now().isoformat()))
        
        return f"已保存: {key} = {value[:100]} (分类: {category})"
    
    @staticmethod
    def get(key: str, category: str = None) -> str:
        """按 key 精确获取。"""
        with sqlite3.connect(DB_PATH) as conn:
            if category:
                row = conn.execute(
                    "SELECT value FROM kv_memory WHERE key = ? AND category = ?",
                    (key, category)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT value FROM kv_memory WHERE key = ?",
                    (key,)
                ).fetchone()
        
        if row:
            return row[0]
        return f"未找到 key='{key}' 的记录"
    
    @staticmethod
    def search(query: str, limit: int = 5) -> list[dict]:
        """全文搜索 key 和 value。"""
        with sqlite3.connect(DB_PATH) as conn:
            # 先用 FTS 搜索
            rows = conn.execute("""
                SELECT k.key, k.value, k.category, k.updated_at
                FROM kv_memory_fts f
                JOIN kv_memory k ON f.rowid = k.id
                WHERE kv_memory_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (query, limit)).fetchall()
            
            # 如果 FTS 没结果，降级为 LIKE 搜索
            if not rows:
                rows = conn.execute("""
                    SELECT key, value, category, updated_at
                    FROM kv_memory
                    WHERE key LIKE ? OR value LIKE ?
                    LIMIT ?
                """, (f"%{query}%", f"%{query}%", limit)).fetchall()
        
        return [
            {"key": r[0], "value": r[1], "category": r[2], "updated_at": r[3]}
            for r in rows
        ]
    
    @staticmethod
    def delete(key: str, category: str = None) -> str:
        """删除记录。"""
        with sqlite3.connect(DB_PATH) as conn:
            if category:
                conn.execute(
                    "DELETE FROM kv_memory WHERE key = ? AND category = ?",
                    (key, category)
                )
            else:
                conn.execute("DELETE FROM kv_memory WHERE key = ?", (key,))
        return f"已删除: {key}"
    
    @staticmethod
    def list_all(limit: int = 20) -> list[dict]:
        """列出所有记忆。"""
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT key, value, category, updated_at FROM kv_memory ORDER BY updated_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        
        return [
            {"key": r[0], "value": r[1], "category": r[2], "updated_at": r[3]}
            for r in rows
        ]


# -----------------------------------------------------------
# 3. 将 KV 存储包装为 LangChain Tool
#    Agent 可通过这两个工具自主管理记忆
# -----------------------------------------------------------

# 初始化数据库
init_db()
store = KVMemoryStore()


@tool
def save_memory(info: str) -> str:
    """保存一条信息到记忆库。格式: 'key::value::category' 或 'key::value'。
    例如: 'user_name::张三::profile' 或 'favorite_color::蓝色'
    
    Args:
        info: 格式化字符串 'key::value::category'
    
    Returns:
        保存结果
    """
    parts = info.split("::")
    if len(parts) == 3:
        key, value, category = parts
    elif len(parts) == 2:
        key, value = parts
        category = "general"
    else:
        return "错误: 格式应为 'key::value' 或 'key::value::category'"
    
    return store.save(key.strip(), value.strip(), category.strip())


@tool
def search_memory(query: str) -> str:
    """搜索记忆库中的信息。
    
    Args:
        query: 搜索关键词
    
    Returns:
        搜索结果列表
    """
    results = store.search(query, limit=5)
    
    if not results:
        return f"未找到与 '{query}' 相关的记忆。"
    
    formatted = []
    for r in results:
        formatted.append(
            f"[{r['category']}] {r['key']} = {r['value'][:100]}"
        )
    
    return "找到以下记忆:\n" + "\n".join(formatted)


# -----------------------------------------------------------
# 4. 演示
# -----------------------------------------------------------

if __name__ == "__main__":
    # 保存一些记忆
    print("=" * 60)
    print("保存记忆")
    print("=" * 60)
    print(save_memory.invoke({"info": "user_name::张三::profile"}))
    print(save_memory.invoke({"info": "language_preference::Python::preferences"}))
    print(save_memory.invoke({"info": "last_topic::LangGraph 状态管理::learning"}))
    print(save_memory.invoke({"info": "favorite_editor::VS Code::preferences"}))
    
    # 精确获取
    print("\n" + "=" * 60)
    print("精确获取")
    print("=" * 60)
    print("user_name =", store.get("user_name"))
    
    # 搜索
    print("\n" + "=" * 60)
    print("搜索记忆")
    print("=" * 60)
    print(search_memory.invoke({"query": "Python"}))
    print()
    print(search_memory.invoke({"query": "preferences"}))
    
    # 列出全部
    print("\n" + "=" * 60)
    print("全部记忆")
    print("=" * 60)
    for item in store.list_all():
        print(f"  [{item['category']}] {item['key']} = {item['value'][:50]}")

"""
============================================================
动手实验建议:
1. 添加 TTL (过期时间) 功能: 超过 N 天未访问的记忆自动清除
2. 实现 memory_priority: 给记忆加权重，重要记忆搜索时排前面
3. 用 Redis 替代 SQLite (真正的 KV 存储)
4. 在 search_memory 中添加 BM25 排序提升搜索质量
5. 实验: 问 Agent "你还记得我叫什么吗？"，看它是否会主动调用 search_memory
============================================================
"""
