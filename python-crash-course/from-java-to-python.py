"""
Python 速通对照：Java / JS / OC / Swift → Python
================================================
读法：每个示例上方标注了你已知语言的等价写法。
不要背语法——理解映射关系即可。代码是给人读的。
"""

# ============================================================
# 1. 变量与类型 —— Python 不需要声明类型
# ============================================================
# Java:  String name = "hello"; int age = 30;
# JS:    let name = "hello"; let age = 30;
# Swift: var name = "hello"; var age = 30
name = "hello"       # 字符串
age = 30             # 整数
price = 19.99        # 浮点数
is_active = True     # 布尔（注意大写 True/False）
nothing = None       # 空值，等价于 Java null / JS null / Swift nil

# Type Hints（可选但推荐——来自 Java 的你最舒服的写法）
# ⚠️ 运行时不做类型检查，只是给 IDE 和人看的
def greet(user: str, times: int) -> str:
    return f"Hello {user}! " * times  # f-string = JS 模板字符串 
# ============================================================
# 2. 集合类型 —— 你最常用的数据结构
# ============================================================

# --- list：等价于 Java ArrayList<T> / JS Array ---
# Java: List<String> items = Arrays.asList("a", "b", "c");
# JS:   const items = ["a", "b", "c"];
items: list = ["a", "b", "c"]
items.append("d")          # 追加 → Java: list.add("d"); JS: push
items[0]                   # 按索引访问
items[-1]                  # 倒数第一个！Java 没有，很实用
items[1:3]                 # 切片 → Java: list.subList(1, 3)
len(items)                 # 长度 → Java: list.size(); JS: array.length

# --- dict：等价于 Java HashMap<String, Object> / JS Object ---
# Java: Map<String, Object> user = new HashMap<>(); user.put("name", "Tom");
# JS:   const user = { name: "Tom" };
user: dict = {"name": "Tom", "age": 30}
user["name"]               # 取值（KeyError 如果 key 不存在）
user.get("name")           # 安全取值（不存在返回 None）
user.get("email", "N/A")   # 带默认值
user["email"] = "t@t.com"  # 设值/新增
for k, v in user.items():  # 遍历 → Java: map.entrySet().forEach()
    print(f"{k} = {v}")

# --- tuple：不可变列表，类似 Java 的不可变 List / Record ---
point = (10, 20)
x, y = point               # 解包 → JS: const [x, y] = point

# --- set：去重集合，等价于 Java HashSet<T> / JS Set ---
tags = {"python", "agent", "ai"}
tags.add("llm")

# ============================================================
# 3. 控制流 —— 和 Java/JS 几乎一样，但注意缩进
# ============================================================
# ⚠️ Python 用缩进定义代码块，没有 {}！
#    混用 Tab 和空格 → IndentationError（最常见的新手坑）

# if/elif/else
score = 85
if score >= 90:           # 冒号开启代码块
    grade = "A"            # 4 空格缩进（不要用 Tab）
elif score >= 80:          # elif = Java 的 else if / JS 的 else if
    grade = "B"
else:
    grade = "C"

# for 循环 —— Python 的 for 是 for-each 语义
# Java: for (String item : items) { ... }
# JS:   for (const item of items) { ... }
for item in items:
    print(item)

# 带索引的循环
for i, item in enumerate(items):   # enumerate = 自带计数器
    print(f"{i}: {item}")

# range() = 生成整数序列
# Java: for (int i = 0; i < 10; i++) { ... }
for i in range(10):        # 0 到 9
    print(i)

# while 循环
count = 0
while count < 5:
    count += 1              # 注意：Python 没有 count++

# 条件表达式（三元运算符）
# Java: String s = x > 0 ? "positive" : "negative";
# JS:   const s = x > 0 ? "positive" : "negative";
s = "positive" if x > 0 else "negative"

# ============================================================
# 4. 函数 —— 没有返回类型声明，但推荐 Type Hints
# ============================================================
# Java: public String add(String a, int b) { return a + b; }
# JS:   const add = (a, b) => a + b
def add(a: str, b: int) -> str:
    """文档字符串：等价于 Java 的 /** Javadoc */"""
    return a + str(b)

# 默认参数
def greet_user(name: str, greeting: str = "Hello") -> str:
    return f"{greeting}, {name}!"

# ⚠️ 可变默认参数的陷阱（经典 bug）！
# 下面这种写法是错误的——同一个 list 会在多次调用间共享：
# def add_item(item, target=[]):  # BAD!
# 正确做法：
def add_item(item: str, target: list = None) -> list:
    if target is None:
        target = []
    target.append(item)
    return target

# 可变参数 *args（类似 Java 的 String... args）
def sum_all(*numbers: int) -> int:
    return sum(numbers)
sum_all(1, 2, 3, 4)  # → 10

# 关键字参数 **kwargs（类似给函数传一个 Map）
def print_info(**kwargs):
    for key, value in kwargs.items():
        print(f"{key}: {value}")
print_info(name="Tom", age=30)

# ============================================================
# 5. 类与对象 —— 注意 self 必须显式写
# ============================================================
# Java 的 this 是隐式的；Python 的 self 必须作为第一个参数显式写出
# 这可能是你从 Java 过来最不适应的一点

class Person:
    """等价于 Java POJO + Lombok @Data"""
    
    # __init__ = 构造函数，等价于 Java 的构造函数
    def __init__(self, name: str, age: int):
        self.name = name      # self.name = 实例属性
        self.age = age        # 不需要先声明字段！
    
    # 实例方法——self 必须写
    def introduce(self) -> str:
        return f"I'm {self.name}, {self.age} years old"
    
    # __str__ = 等价于 Java 的 toString()
    def __str__(self) -> str:
        return f"Person(name={self.name}, age={self.age})"


# 继承
class Student(Person):  # 等价于 Java: class Student extends Person
    def __init__(self, name: str, age: int, school: str):
        super().__init__(name, age)   # 调用父类构造
        self.school = school

# ============================================================
# 6. 异常处理 —— try/except 而不是 try/catch
# ============================================================
try:
    result = 10 / 0
except ZeroDivisionError as e:      # Java: catch (ArithmeticException e)
    print(f"错误: {e}")
except Exception as e:              # 通用异常
    print(f"未知错误: {e}")
else:                               # 没有异常时执行（Java 没有对应）
    print("一切正常")
finally:                            # 始终执行 = Java 的 finally
    print("清理资源")

# ============================================================
# 7. 文件操作 —— with 自动管理资源
# ============================================================
# Java: try (BufferedReader r = new BufferedReader(...)) { ... }
# with 语句 = Java 的 try-with-resources / Swift 的 defer
with open("test.txt", "w", encoding="utf-8") as f:
    f.write("Hello Python!")

with open("test.txt", "r", encoding="utf-8") as f:
    content = f.read()

# ============================================================
# 8. List Comprehension —— Java Stream 的 Python 等价物
# ============================================================
numbers = [1, 2, 3, 4, 5]

# Java: numbers.stream().filter(n -> n % 2 == 0).map(n -> n * 2).collect(toList())
evens_doubled = [n * 2 for n in numbers if n % 2 == 0]
# → [4, 8]

# 嵌套循环的 comprehension
# Java: 双层 for 循环构建 pairs
pairs = [(x, y) for x in range(3) for y in range(2)]
# → [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)]

# dict comprehension
square_map = {n: n**2 for n in numbers}
# → {1: 1, 2: 4, 3: 9, 4: 16, 5: 25}

# ============================================================
# 9. import —— 和 Java import 类似但更灵活
# ============================================================
# ⚠️ import 是运行时执行的（不是编译时），循环导入会崩
import json                 # 导入整个模块
from json import loads      # 只导入一个函数
import numpy as np          # 别名 → Java: import java.util.List as JList 不常见

# 常用标准库
# json    → Java: Jackson/Gson
# os      → Java: java.io.File + System
# sys     → Java: System
# re      → Java: java.util.regex
# datetime→ Java: java.time

# ============================================================
# 10. hasattr() —— 运行时检查对象是否有某个属性
# ============================================================
# Java 类比: instanceof + 反射检查方法是否存在
# JS 类比: 'property' in object 或 typeof obj.method === 'function'

# Agent 开发中，hasattr() 常用于检查 LLM 响应：
# if hasattr(msg, "tool_calls"):  # 模型是否要求调用工具？
class MyObj:
    def say_hello(self):
        return "hello!"

obj = MyObj()
print(hasattr(obj, "say_hello"))   # True  — 有这个方法
print(hasattr(obj, "unknown"))     # False — 没有
print(hasattr(msg := type('x', (), {'tool_calls': ['calc']})(), "tool_calls"))  # True

# ============================================================
# 11. asyncio + async/await —— Python 异步编程
# ============================================================
# Java 类比: CompletableFuture + @Async
# JS 类比: Promise + async/await（几乎一模一样！）
# Swift 类比: Task + async/await (Swift 5.5+)

import asyncio

# 普通函数 vs 异步函数
def sync_fetch(url: str) -> str:
    return f"data from {url}"  # 同步阻塞

async def async_fetch(url: str) -> str:
    await asyncio.sleep(0.1)   # 模拟 I/O 等待（不阻塞线程）
    return f"data from {url}"

# await 必须在 async 函数内使用——和 JS/Swift 一致

async def demo_async():
    # 顺序执行
    r1 = await async_fetch("url1")
    r2 = await async_fetch("url2")
    print(f"顺序: {r1}, {r2}")

    # 并行执行 — asyncio.gather() ≈ Promise.all() / TaskGroup
    results = await asyncio.gather(
        async_fetch("url1"),
        async_fetch("url2"),
        async_fetch("url3"),
    )
    print(f"并行: {results}")

# 运行：asyncio.run(demo_async())
# ⚠️ Jupyter/交互环境可能不需要 asyncio.run()

# Agent 场景：并行调用多个工具（get_weather、get_stock 同时查询）
# await asyncio.gather(get_weather("北京"), get_stock("AAPL"))

# ============================================================
# 12. 自定义 Exception 类
# ============================================================
# Java 类比: class MyException extends RuntimeException { ... }
# JS 类比: class MyError extends Error { ... }

class AgentError(Exception):
    """Agent 通用异常"""
    pass

class ToolNotFoundError(AgentError):
    """工具未找到异常"""
    def __init__(self, tool_name: str):
        self.tool_name = tool_name
        super().__init__(f"工具 '{tool_name}' 未注册")

class ToolExecutionError(AgentError):
    """工具执行失败异常"""
    pass

# 使用示例（Agent 循环中常见模式）
try:
    raise ToolNotFoundError("get_weather")
except ToolNotFoundError as e:
    print(f"捕获: {e}")  # 捕获: 工具 'get_weather' 未注册
except AgentError:       # 父类也能捕获子类
    print("其他 Agent 错误")
finally:
    pass  # 清理资源

# ============================================================
# 13. Java 开发者最常见的 5 个 Python 坑
# ============================================================
# 坑1：缩进就是代码块！没有 {}
# 坑2：self 必须显式写在方法的第一个参数
# 坑3：可变对象作为默认参数会共享
# 坑4：== 比较值，is 比较内存地址（is ≈ Java 的 ==）
# 坑5：import 是运行时执行的，循环导入直接崩溃

# 快速检查清单
# ✅ 每行末尾不用分号
# ✅ 代码块不用 {}，用缩进
# ✅ 方法第一个参数写 self
# ✅ Type Hints 推荐写（和 Java 一样舒服）
# ✅ 用 venv 隔离依赖（和 npm/maven 一样重要）
# ✅ async/await 需要 asyncio.run() 驱动（不像 JS 自动识别）

if __name__ == "__main__":
    print("Python 速通对照文件加载完成！")
    print("→ 逐个函数阅读上面的代码和注释即可")
    print("→ 不需要背，理解映射关系就够了")
    print()
    print("新增章节 (v2) 包含第 2 周所需的：")
    print("  • hasattr() — 运行时属性检查")
    print("  • asyncio + async/await — 并行执行工具")
    print("  • 自定义 Exception — Agent 错误处理")
