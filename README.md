# Agent 开发 8 周学习工程

## 适合谁

- 有多年 Java / Objective-C / Swift / JavaScript 经验
- 零 Python 基础
- 想系统性掌握 AI Agent 开发全链路

## 学习方法：三层策略

| 层级 | 占比 | 方法 | 适用内容 |
|------|------|------|---------|
| Read & Run | 60% | 读注释中的 Java/JS 类比，改参数观察行为变化 | Python 语法、API 格式、工具定义 |
| Hand-type Core | 25% | 关屏凭记忆手敲 react_loop.py、basic_graph.py、第8周主文件 | ReAct 循环、StateGraph、综合项目 |
| Modify & Break | 15% | 刻意破坏运行中的 Agent 然后修复 | 理解容错、状态流转、Agent 决策边界 |

## 项目结构

```
agent-learning-labs/
├── README.md                   # 本文件
├── requirements.txt            # 全局依赖锁定
├── pyproject.toml              # 包工程化配置（setuptools 自动发现 week_* 包）
├── .gitignore
├── .env.example                # API Key 配置模板
├── python-crash-course/        # Python 速通对照（Java/JS → Python）
├── week_01_api_prompt/         # 第1周：API调用与Prompt控制
├── week_02_function_calling/   # 第2周：手写Function Calling循环 ⭐地基（+MCP协议）
├── week_03_langgraph/          # 第3周：LangGraph与状态机（+Checkpoint持久化专题）
├── week_04_memory/             # 第4周：记忆系统
├── week_05_planning_reflection/# 第5周：规划与反思 ⭐分水岭
├── week_06_multi_agent/        # 第6周：多智能体协作（+Manager-Worker分层模式）
├── week_07_engineering/        # 第7周：工程化与追踪（+SSE流式API）
└── week_08_capstone/           # 第8周：综合大项目（代码审查Agent）
```

## 快速开始

```bash
cd /Users/gongdeyin/Desktop/project/agent-learning-labs
source venv/bin/activate
pip install -r requirements.txt
pip install -e .   # 注册为可导入包：跨目录模块复用不再需要 PYTHONPATH
cp .env.example .env
# 编辑 .env 填入 OPENAI_API_KEY
```

## 运行方式（包结构）

所有目录已重命名为合法包名（`week-04-memory/day05-07` → `week_04_memory/day05_07`），
脚本之间通过**绝对包路径**互相导入，两种等价运行方式：

```bash
# 方式一：模块方式（推荐，需在项目根目录执行）
python -m week_04_memory.day05_07.study_buddy

# 方式二：直接跑脚本文件（pip install -e . 之后等效）
python week_04_memory/day05_07/study_buddy.py
```

> 原理：`pip install -e .` 把项目根目录注册进模块搜索路径，所以任何脚本里
> `from week_04_memory.day01_02.conversation_summarizer import ...` 都能直接解析。
> 新增模块：新目录加空 `__init__.py`，目录结构变化后重跑一次 `pip install -e .` 即可，无需改 pyproject.toml。

## 进度追踪

| 周次 | 主题 | 状态 | 交付物 |
|------|------|------|--------|
| 第1周 | API调用与Prompt控制 | ⬜ | 命令行个人助理 |
| 第2周 | 手写Function Calling循环 | ⬜ | 自决策工具调用Agent |
| 第3周 | LangGraph与状态机 | ⬜ | 科技资讯搜索Agent |
| 第4周 | 记忆系统 | ⬜ | 私人学习助手Agent |
| 第5周 | 规划与反思 | ⬜ | 数据分析Agent |
| 第6周 | 多智能体协作 | ⬜ | 内容创作团队Agent |
| 第7周 | 工程化与追踪 | ⬜ | FastAPI封装的Agent服务 |
| 第8周 | 综合大项目 | ⬜ | 代码审查Agent |

## 每周 Git 里程碑

```bash
# 每周日完成当前周全部任务后打 tag
git tag -a week-1 -m "完成: API调用与Prompt控制"
git tag -a week-2 -m "完成: 手写Function Calling循环"
# ... 以此类推
```
