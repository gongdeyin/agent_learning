# 第8周: Capstone — 大项目实战

**学习目标:** 综合运用前 7 周的技术栈，独立完成一个完整的 Agent 项目。

---

## 项目选题

| 选题 | 描述 | 推荐度 | 适合背景 |
|------|------|--------|---------|
| **代码审查 Agent** | 自动 Code Review，检测 Bug、安全漏洞、代码规范 | ⭐⭐⭐⭐⭐ | iOS/移动开发 (贴近工作) |
| **旅行规划师 Agent** | 多步骤旅行规划，含预算管理、日程编排 | ⭐⭐⭐⭐ | 通用 |

---

## 为什么推荐代码审查 Agent？

作为 iOS 开发者，代码审查 Agent 与你的日常工作紧密相关：

1. **实用性强:** 可以直接用来 Review 你自己的 Swift/ObjC 代码
2. **技术栈吻合:** 你熟悉代码结构、安全规范、设计模式
3. **展示价值高:** 面试时展示一个自动 Code Review 工具 = 巨大加分项
4. **扩展性好:** 可以从 iOS 扩展到其他语言

---

## 两个项目的技术对比

| 维度 | 代码审查 Agent | 旅行规划师 |
|------|---------------|-----------|
| 核心 Agent 模式 | Multi-Agent + RAG + Reflection | Plan-and-Execute + Reflection |
| 记忆系统 | RAG (代码模式库) + KV (规则库) | KV (偏好) + 摘要 (对话) |
| 工具集 | git diff, AST 解析, 规则引擎 | 机票/酒店搜索, 预算计算 |
| 安全要求 | 中 (代码不离开本地) | 低 |
| 输出形式 | Markdown Review 报告 | 结构化行程 + 预算表 |
| LangSmith | 追踪每次 Review 质量 | 追踪计划生成质量 |
| 评估 | 用已知 Bug 的代码测试检出率 | 用标准行程检查完整性 |
| 学习曲线 | ⭐⭐⭐ (中等) | ⭐⭐⭐⭐ (较复杂) |
| 日常使用频率 | 高 (每天写代码) | 低 (偶尔出游) |

---

## 建议学习节奏

```
Day 1-2: 项目设计 — 画图、定工具、写 README
Day 3-4: 核心实现 — Agent 图 + 工具开发
Day 5-6: 完善功能 — 记忆 + 评估 + 日志
Day 7:   文档 + 演示 — README、Demo 视频、PPT
```

---

## 🎁 可选加分项

### Gradio Web UI（从第 7 周移入）

如果你在基础功能完成后还有余力，可以给项目配一个 Web 界面：

```bash
# 安装 Gradio
pip install gradio

# 运行 Gradio UI（参考 week-08-capstone/gradio_ui.py）
python gradio_ui.py
```

`gradio_ui.py` 提供了两套 UI 模板：
1. **简单聊天界面** — `gr.ChatInterface`，3 行代码出效果
2. **多 Tab 控制台** — 聊天 + 状态 + 配置 + 日志，四个面板

只需把 `agent_reply()` 函数替换为你的真实 Agent 调用即可，其他界面代码无需改动。

### 其他加分项
- 部署到 HuggingFace Spaces（免费托管 Gradio 应用）
- 接入 GitHub/GitLab Webhook（代码审查 Agent）
- 添加 Docker 化部署
- 编写评测报告和使用文档

---

## 开始之前

- [ ] 选择你感兴趣的选题
- [ ] 阅读对应选题的 README.md
- [ ] 画出 Agent 状态图 (节点 + 边 + 条件分支)
- [ ] 列出所有需要的工具
- [ ] 确定数据存储方案
- [ ] 设定成功的标准 (什么算"做完"？)
- [ ] （可选）参考 `gradio_ui.py` 给项目配 UI
