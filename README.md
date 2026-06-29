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
├── .gitignore
├── .env.example                # API Key 配置模板
├── python-crash-course/        # Python 速通对照（Java/JS → Python）
├── week-01-api-prompt/         # 第1周：API调用与Prompt控制
├── week-02-function-calling/   # 第2周：手写Function Calling循环 ⭐地基
├── week-03-langgraph/          # 第3周：LangGraph与状态机
├── week-04-memory/             # 第4周：记忆系统
├── week-05-planning-reflection/# 第5周：规划与反思 ⭐分水岭
├── week-06-multi-agent/        # 第6周：多智能体协作
├── week-07-engineering/        # 第7周：工程化与追踪
└── week-08-capstone/           # 第8周：综合大项目（代码审查Agent）
```

## 快速开始

```bash
cd /Users/gongdeyin/Desktop/project/agent-learning-labs
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入 OPENAI_API_KEY
```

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
