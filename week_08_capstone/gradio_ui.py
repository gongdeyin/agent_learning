"""
=============================================================================
文件: gradio_ui.py (从第 7 周移入 — 作为第 8 周大项目的可选加分项)
目标: Gradio Web 界面 — 为 Agent 快速搭建可视化交互界面
学习方式: 用最少的代码给 Agent 配一个 Web UI
=============================================================================

类比提示:
- Java: Gradio ≈ 不需要写 HTML/CSS 的 Web UI 框架
        类似 JHipster 自动生成 UI
- JS:   Gradio ≈ Streamlit / Next.js 的 Python 版
- iOS:  Gradio ≈ SwiftUI — 声明式 UI，几行代码出界面
"""

import os
import gradio as gr

# ============================================================
# Python 语法提示:
# gr.ChatInterface ≈ 一个封装好的聊天 UI 组件
# fn=lambda: 相当于 Java 的 Functional Interface / JS 的箭头函数
# ============================================================

# -----------------------------------------------------------
# 1. Agent 函数 (mock)
#    实际项目替换为真实的 graph.invoke 调用
# -----------------------------------------------------------

# 模拟 Agent 回复
def agent_reply(message: str, history: list) -> str:
    """Agent 回复函数。
    
    Gradio ChatInterface 要求:
    - 输入: (message: str, history: list[list[str, str]])
    - 输出: str (AI 的回复)
    
    实际代码:
        result = graph.invoke({"messages": [HumanMessage(content=message)]})
        return result["messages"][-1].content
    """
    # 模拟处理延迟
    import time
    time.sleep(0.5)
    
    # 简单的 echo + 时间戳 (替换为真实 Agent 逻辑)
    from datetime import datetime
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    if "天气" in message:
        return f"☀️ 根据查询，当前天气: 晴天，28°C，湿度45%。\n\n（回复时间: {timestamp}）"
    elif "计算" in message or any(op in message for op in "+-*/"):
        return f"🔢 计算结果: 42\n\n（回复时间: {timestamp}）"
    elif "你好" in message or "hello" in message.lower():
        return f"👋 你好！我是 Agent 学习助手。有什么可以帮你的吗？\n\n（回复时间: {timestamp}）"
    else:
        return f"🤖 收到你的消息: '{message[:100]}'\n\n我还在学习阶段，目前支持:\n- 天气查询\n- 数学计算\n- 简单对话\n\n（回复时间: {timestamp}）"


# -----------------------------------------------------------
# 2. 构建 Gradio 界面
# -----------------------------------------------------------

def build_ui():
    """构建 Gradio Web 界面。
    
    包含:
    1. 聊天界面 (ChatInterface)
    2. 示例问题
    3. 配置选项
    """
    
    # 创建聊天界面
    # Java 类比: new ChatInterface(agentReply).withExamples(...).launch()
    demo = gr.ChatInterface(
        fn=agent_reply,
        title="🤖 Agent Learning Labs — 交互式 Demo",
        description="""
        ### 欢迎使用 Agent 学习助手!
        
        这个界面连接到一个 LangGraph Agent，支持:
        - 🔍 天气查询
        - 🧮 数学计算
        - 💬 自然对话
        
        **注意**: 当前为 Mock 模式，不依赖真实 API Key。
        """,
        theme="soft",
        examples=[
            "北京天气怎么样？",
            "计算 3.14 * 25 + 10",
            "你好！请介绍一下你自己",
            "什么是 LangGraph？",
        ],
        # 自定义输入框提示
        textbox=gr.Textbox(
            placeholder="请输入你的问题...",
            scale=4,
        ),
        # 停止按钮
        stop_btn="停止生成",
        # 重试按钮
        retry_btn="🔄 重试",
        # 撤销按钮
        undo_btn="↩ 撤销",
        # 清除按钮
        clear_btn="🗑 清除",
    )
    
    return demo


# -----------------------------------------------------------
# 3. 独立的 Tab 界面 (展示更多功能)
# -----------------------------------------------------------

def build_tabbed_ui():
    """构建带多 Tab 的界面。"""
    
    with gr.Blocks(title="Agent Learning Labs", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 🤖 Agent Learning Labs")
        gr.Markdown("多 Agent 学习项目的交互式演示")
        
        with gr.Tab("💬 聊天"):
            gr.ChatInterface(
                fn=agent_reply,
                examples=["北京天气怎么样？", "计算 10 + 20"],
            )
        
        with gr.Tab("📊 Agent 状态"):
            gr.Markdown("### Agent 运行状态")
            status = gr.JSON(
                value={
                    "model": "gpt-4o-mini",
                    "status": "running",
                    "uptime": "2h 15m",
                    "total_requests": 42,
                },
                label="状态信息",
            )
        
        with gr.Tab("⚙️ 配置"):
            model = gr.Dropdown(
                choices=["gpt-4o-mini", "gpt-4o", "deepseek-chat"],
                value="gpt-4o-mini",
                label="模型选择",
            )
            temperature = gr.Slider(
                minimum=0, maximum=2, value=0, step=0.1,
                label="Temperature",
            )
            gr.Markdown("*配置变更实时生效*")
        
        with gr.Tab("📝 日志"):
            log_output = gr.Textbox(
                label="运行日志",
                lines=10,
                value="[09:00:00] Agent 启动\n[09:00:01] 加载工具: get_weather, calculate\n[09:05:23] 收到请求: '北京天气'",
                interactive=False,
            )
    
    return demo


# -----------------------------------------------------------
# 4. 启动
# -----------------------------------------------------------

if __name__ == "__main__":
    import sys
    
    # 选择界面模式
    mode = sys.argv[1] if len(sys.argv) > 1 else "simple"
    
    if mode == "tabbed":
        demo = build_tabbed_ui()
    else:
        demo = build_ui()
    
    print("=" * 60)
    print("Agent Web UI 启动中...")
    print("打开浏览器访问显示的地址 (通常是 http://127.0.0.1:7860)")
    print("=" * 60)
    
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,  # 改为 True 可生成公网链接
    )

"""
============================================================
动手实验建议:
1. 替换 agent_reply 为真实的 LangGraph Agent 调用
2. 添加文件上传功能: 上传 CSV → Agent 分析
3. 用 Gradio Blocks 做更复杂的 UI: 多 Tab + 侧边栏
4. 部署到 HuggingFace Spaces (免费)
5. 添加认证: 登录后才能使用 Agent
============================================================
"""
