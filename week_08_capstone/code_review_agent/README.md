# 代码审查 Agent — Code Review Agent

**一句话描述:** 自动审查代码变更，用 Multi-Agent 协作检测 Bug、安全漏洞和代码规范问题。

---

## 🎯 为什么选这个项目？

如果你是 iOS 开发者，这个项目能：
- 直接 Review Swift/ObjC 代码
- 深度理解代码分析工具链
- 产出可日常使用的工具
- 面试时展示 = 巨大加分

---

## 📁 建议目录结构

```
code-review-agent/
├── README.md                 # 项目说明 (本文件)
├── requirements.txt          # Python 依赖
├── agent_graph.py            # 主 Agent 图 (编排)
├── agents/
│   ├── diff_analyzer.py      # 差异分析 Agent (解析 git diff)
│   ├── bug_detector.py       # Bug 检测 Agent (安全/逻辑/空指针)
│   ├── style_checker.py      # 代码规范 Agent (命名/格式/设计模式)
│   └── report_writer.py      # 报告生成 Agent (汇总 + 建议)
├── tools/
│   ├── git_tools.py          # git diff / git log 工具
│   ├── ast_tools.py          # AST 解析工具 (Python ast / Swift syntax)
│   └── rule_engine.py        # 规则引擎 (加载自定义规则 YAML)
├── memory/
│   ├── bug_patterns.py       # Bug 模式库 (ChromaDB RAG)
│   └── codebase_knowledge.py # 代码库知识 (目录结构、模块关系)
├── evaluation/
│   ├── test_cases.py         # 已知 Bug 的测试用例
│   └── metrics.py            # 检出率、误报率统计
├── api/
│   ├── server.py             # FastAPI 封装
│   └── webhook_handler.py    # GitHub/GitLab Webhook 集成
└── demo/
    ├── sample_diff.txt       # 示例 git diff
    └── expected_report.md    # 期望输出
```

---

## 🧰 工具列表

| 工具 | 功能 | 实现方式 |
|------|------|---------|
| `get_diff` | 获取 git diff | subprocess 调用 git |
| `get_file_content` | 获取文件完整内容 | 读取本地文件 |
| `parse_ast` | 解析代码为 AST | Python `ast` 模块 / Swift `sourcekit-lsp` |
| `check_rule` | 检查代码是否符合规则 | YAML 规则引擎 |
| `search_bug_patterns` | 搜索已知 Bug 模式 (RAG) | ChromaDB 向量搜索 |
| `save_review_result` | 保存 Review 结果 | SQLite KV 存储 |

---

## 🔄 状态图设计

```
START
  │
  ▼
┌──────────────┐
│ input_gate   │ ← Guardrail: 检查输入 (git diff 非空、文件存在)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│diff_analyzer │ ← Agent 1: 解析 diff，识别变更范围
└──────┬───────┘
       │
       ├──────────────────────────────────┐
       ▼                                  ▼
┌──────────────┐                  ┌──────────────┐
│bug_detector  │                  │style_checker │ ← 两个 Agent 并行
│ (Bug/安全)   │                  │ (规范/模式)   │
└──────┬───────┘                  └──────┬───────┘
       │                                  │
       └────────────┬─────────────────────┘
                    ▼
            ┌──────────────┐
            │report_writer │ ← Agent 4: 汇总 → Markdown 报告
            └──────┬───────┘
                   │
                   ▼
            ┌──────────────┐
            │ reflection   │ ← Reflection: 是否有遗漏？(可选，1-3 轮)
            └──────┬───────┘
                   │ (通过或 3 轮后)
                   ▼
                  END
```

---

## 🔑 关键技术点

### 1. Multi-Agent 分工
- **diff_analyzer**: 有 git 工具，负责解析变更
- **bug_detector**: 有 RAG 工具 (搜索历史 Bug 模式)，有 AST 工具
- **style_checker**: 有规则引擎工具 (YAML 规则)
- **report_writer**: 纯推理 Agent，汇总并格式化

### 2. RAG 记忆系统
- 收集常见的 Swift/iOS Bug 模式存入 ChromaDB
- Agent 在审查时自动检索相似模式
- 示例模式: retain cycle, force unwrap, main thread blocking, delegate memory leak

### 3. Reflection
- report_writer 出报告 → reflector 检查是否遗漏关键检查项
- 如果发现遗漏 → 回到对应 Agent 重新检查
- 最多 2 次反思循环

### 4. Guardrail
- 输入: 检查 diff 不为空、文件大小合理、不包含敏感信息
- 输出: 检查报告不含代码泄露 (如完整的密钥)

---

## �� 运行方式

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 设置 API Key
export OPENAI_API_KEY="your-key"

# 3. 对当前 git 仓库的 staged changes 进行审查
python agent_graph.py --diff-staged

# 4. 对指定文件进行审查
python agent_graph.py --file path/to/ViewController.swift

# 5. 对 PR diff 进行审查 (通过 GitHub API)
python agent_graph.py --pr-url https://github.com/user/repo/pull/123

# 6. 启动 API 服务 (GitHub Webhook)
python api/server.py
```

---

## 📊 评估方法

| 指标 | 目标 | 测量方法 |
|------|------|---------|
| Bug 检出率 | > 80% | 用 20 个已知 Bug 的代码测试 |
| 误报率 | < 20% | 统计标记为 Bug 但实际不是的比例 |
| 覆盖率 | 检查所有变更行 | 对比 diff 行数 vs 报告中提到的行数 |
| 平均耗时 | < 30s | 计时统计 |

---

## 🔄 与 iOS 开发的关联

- **Swift 特有 Bug 检测**: force unwrap、retain cycle、main thread UI update
- **iOS 设计模式检查**: MVC/MVVM 是否正确使用、Delegate 回调是否正确
- **安全**: 硬编码密钥检查、HTTPS 强制检查、Keychain 使用是否正确
- **性能**: 主线程阻塞检测、内存泄漏模式

---

## 📝 交付物

- [ ] 可运行的 `agent_graph.py`
- [ ] 3+ 个工具的完整实现
- [ ] Bug 模式库 (至少 10 条)
- [ ] 5 个测试用例 (故意带 Bug 的代码)
- [ ] 评估报告 (检出率、误报率)
- [ ] README (含架构图 + 运行说明)
- [ ] 5 分钟 Demo 视频或 Live Demo
