"""
=============================================================================
文件: sqlite_tools.py
目标: SQLite 工具定义 — run_sql_query (仅允许 SELECT) + 安全策略
学习方式: 理解 Tool Safety — 如何让 Agent 用工具但不搞破坏
=============================================================================

类比提示:
- Java: SQLiteTool ≈ 一个受限的 JDBC wrapper，只执行 SELECT
        ≈ @Repository 但只有 readOnly=true 的事务
- JS:   ≈ 一个只读的 database client，禁止 INSERT/UPDATE/DELETE
- 安全设计: "最小权限原则" — Agent 只获得它需要的权限，不多不少
        如果 Agent 需要写操作，应该通过单独的、审核过的接口
"""

import sqlite3
import os
from langchain.tools import tool

# ============================================================
# Python 语法提示:
# sqlite3 的 execute() 每次只能执行一条语句 — 天然防止 SQL 注入多语句攻击
# Python: conn.execute("SELECT ...", (param,)) ≈ Java: PreparedStatement
# 参数化查询防止 SQL 注入: 不要用 f"SELECT ... WHERE x = '{user_input}'"
# ============================================================

DB_PATH = "./data_analysis.db"

# -----------------------------------------------------------
# 1. 数据库初始化 + 示例数据
#    Java 类比: @PostConstruct + schema.sql + data.sql
# -----------------------------------------------------------

def init_sample_db():
    """创建示例数据库，填充销售数据。"""
    with sqlite3.connect(DB_PATH) as conn:
        # 创建表
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                product TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                region TEXT NOT NULL
            );
            
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                unit_cost REAL NOT NULL
            );
            
            DELETE FROM sales;
            DELETE FROM products;
        """)
        
        # 插入示例数据
        sample_sales = [
            ("2026-01-15", "笔记本电脑", "电子产品", 5, 5999.0, "华北"),
            ("2026-01-16", "机械键盘", "外设", 20, 399.0, "华东"),
            ("2026-01-17", "显示器", "外设", 8, 2499.0, "华南"),
            ("2026-02-01", "笔记本电脑", "电子产品", 3, 5999.0, "华北"),
            ("2026-02-05", "鼠标", "外设", 50, 99.0, "华东"),
            ("2026-02-10", "显示器", "外设", 12, 2499.0, "华南"),
            ("2026-03-01", "笔记本电脑", "电子产品", 10, 6199.0, "华北"),
            ("2026-03-15", "机械键盘", "外设", 25, 429.0, "华东"),
            ("2026-03-20", "鼠标", "外设", 60, 109.0, "华南"),
        ]
        conn.executemany(
            "INSERT INTO sales (date, product, category, quantity, price, region) VALUES (?, ?, ?, ?, ?, ?)",
            sample_sales,
        )
        
        sample_products = [
            ("笔记本电脑", "电子产品", 4500.0),
            ("显示器", "外设", 1800.0),
            ("机械键盘", "外设", 250.0),
            ("鼠标", "外设", 50.0),
        ]
        conn.executemany(
            "INSERT INTO products (name, category, unit_cost) VALUES (?, ?, ?)",
            sample_products,
        )
    
    print(f"示例数据库已初始化: {os.path.abspath(DB_PATH)}")
    print(f"  sales 表: {len(sample_sales)} 行")
    print(f"  products 表: {len(sample_products)} 行")


# -----------------------------------------------------------
# 2. 安全的 SQL 工具 (仅 SELECT)
#    Java 类比: @Repository(readOnly=true) 的只读 DAO
# -----------------------------------------------------------

# 危险关键词黑名单 — 任何包含这些关键词的语句都会被拒绝
FORBIDDEN_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
    "CREATE", "TRUNCATE", "REPLACE", "ATTACH", "DETACH",
]

def is_safe_query(sql: str) -> tuple[bool, str]:
    """检查 SQL 是否安全（仅允许 SELECT）。
    
    Java 类比: SecurityManager.checkPermission()
    
    Returns:
        (is_safe, error_message)
    """
    sql_upper = sql.strip().upper()
    
    # 必须以 SELECT 开头
    if not sql_upper.startswith("SELECT"):
        return False, "只允许 SELECT 查询"
    
    # 检查是否包含被禁止的关键词
    for keyword in FORBIDDEN_KEYWORDS:
        # 用词边界检查，避免误判 (如 "SELECT * FROM updates" 中的 "UPDATE")
        import re
        pattern = r'\b' + keyword + r'\b'
        if re.search(pattern, sql_upper):
            return False, f"禁止使用 {keyword} 语句"
    
    # 禁止多语句 (防止 SELECT 1; DROP TABLE sales;)
    if ";" in sql.strip().rstrip(";"):
        return False, "不允许执行多条语句"
    
    return True, ""


@tool
def run_sql_query(sql: str) -> str:
    """执行只读 SQL 查询（仅允许 SELECT）。数据库中有 sales 和 products 表。
    
    表结构:
    - sales(id, date, product, category, quantity, price, region)
    - products(id, name, category, unit_cost)
    
    Args:
        sql: SELECT 查询语句
    
    Returns:
        查询结果的格式化文本
    """
    # 安全检查
    is_safe, error = is_safe_query(sql)
    if not is_safe:
        return f"SQL 查询被拒绝: {error}"
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row  # 让结果可按列名访问
            cursor = conn.execute(sql)
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            
            if not rows:
                return "查询结果为空。"
            
            # 格式化结果
            result_lines = [
                " | ".join(columns),
                "-" * (len(" | ".join(columns))),
            ]
            for row in rows[:20]:  # 最多返回 20 行
                result_lines.append(" | ".join(str(row[col]) for col in columns))
            
            if len(rows) > 20:
                result_lines.append(f"... 还有 {len(rows) - 20} 行未显示")
            
            result_lines.append(f"\n共 {len(rows)} 行")
            return "\n".join(result_lines)
            
    except sqlite3.Error as e:
        return f"SQL 执行错误: {str(e)}"


@tool
def get_table_schema(table_name: str = "") -> str:
    """查看数据库表结构。
    
    Args:
        table_name: 表名（为空则列出所有表）
    
    Returns:
        表结构描述
    """
    with sqlite3.connect(DB_PATH) as conn:
        if table_name:
            cursor = conn.execute(f"PRAGMA table_info({table_name})")
            rows = cursor.fetchall()
            if not rows:
                return f"表 '{table_name}' 不存在"
            lines = [f"表 {table_name} 结构:"]
            for r in rows:
                lines.append(f"  {r[1]} ({r[2]})" + (" NOT NULL" if r[3] else "") + (f" DEFAULT {r[4]}" if r[4] else ""))
            return "\n".join(lines)
        else:
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [r[0] for r in cursor.fetchall()]
            return "数据库中的表:\n" + "\n".join(f"  - {t}" for t in tables)


# -----------------------------------------------------------
# 3. 测试
# -----------------------------------------------------------

if __name__ == "__main__":
    init_sample_db()
    
    # 安全查询示例
    safe_queries = [
        "SELECT category, SUM(quantity * price) as revenue FROM sales GROUP BY category",
        "SELECT product, SUM(quantity) as total_qty FROM sales GROUP BY product ORDER BY total_qty DESC",
        "SELECT region, COUNT(*) as orders, AVG(price) as avg_price FROM sales GROUP BY region",
    ]
    
    for sql in safe_queries:
        print("\n" + "=" * 60)
        print(f"SQL: {sql}")
        print("=" * 60)
        result = run_sql_query.invoke({"sql": sql})
        print(result)
    
    # 危险查询 — 应被拒绝
    print("\n" + "=" * 60)
    print("安全测试: 危险查询应被拒绝")
    print("=" * 60)
    dangerous = [
        "DELETE FROM sales",
        "DROP TABLE sales",
        "SELECT 1; DROP TABLE sales;",
    ]
    for sql in dangerous:
        result = run_sql_query.invoke({"sql": sql})
        print(f"  {sql[:50]}... → {result[:80]}")

"""
============================================================
动手实验建议:
1. 添加更多示例数据：员工表、订单表等
2. 实现数据可视化：查询结果自动生成 Matplotlib 图表
3. SQL 优化建议：分析 EXPLAIN QUERY PLAN 结果，提示索引建议
4. 添加查询缓存：相同 SQL 的结果缓存 5 分钟
5. 实现自然语言转 SQL：让 Agent 把用户问题转为 SQL 查询
============================================================
"""
