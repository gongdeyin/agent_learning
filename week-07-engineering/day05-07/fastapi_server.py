"""
=============================================================================
文件: fastapi_server.py
目标: FastAPI 封装 Agent 为 REST API — 让 Agent 成为可调用的 Web 服务
学习方式: 理解 Agent 的生产化部署 — 从脚本变成服务
=============================================================================

类比提示:
- Java: FastAPI ≈ Spring Boot @RestController — 把函数暴露为 HTTP API
        路由 ≈ @GetMapping("/weather") 方法
        Pydantic schema ≈ @RequestBody DTO
- JS:   FastAPI ≈ Express.js 路由 — 但自带 OpenAPI/Swagger 文档
- iOS 类比: 这是 Agent 的 "后端服务" — 就像你的 iOS App 调用的 REST API
"""

import os
import json
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# ============================================================
# Python 语法提示:
# FastAPI 的路由装饰器 ≈ Java: @GetMapping/@PostMapping
# Pydantic BaseModel ≈ Java: @RequestBody DTO / JS: Zod schema
# async def ≈ Java: CompletableFuture / JS: async function
# ============================================================

# -----------------------------------------------------------
# 1. 请求/响应模型
# -----------------------------------------------------------

class ChatRequest(BaseModel):
    """聊天请求。
    
    Java 类比:
    public record ChatRequest(
        @NotNull String message,
        @Nullable String sessionId
    ) {}
    """
    message: str = Field(..., description="用户消息", min_length=1, max_length=5000)
    session_id: Optional[str] = Field(None, description="会话 ID (用于多轮对话)")


class ChatResponse(BaseModel):
    """聊天响应。"""
    session_id: str
    message: str
    timestamp: str
    tokens_used: Optional[int] = None
    duration_ms: Optional[float] = None


class HealthResponse(BaseModel):
    """健康检查响应。"""
    status: str
    version: str
    timestamp: str
    model: str


# -----------------------------------------------------------
# 2. Agent 服务 (封装 Agent 逻辑)
# -----------------------------------------------------------

class AgentService:
    """Agent 服务 — 封装 Agent 实例和会话管理。
    
    Java 类比:
    @Service class AgentService {
        private Map<String, List<Message>> sessions;
        private ChatOpenAI llm;
        // ...
    }
    """
    
    def __init__(self):
        # 简化实现 — 不依赖真实 LLM (避免需要 API Key)
        self.sessions: dict = {}
        self.version = "1.0.0"
        self.model = "gpt-4o-mini"
    
    def chat(self, message: str, session_id: Optional[str] = None) -> ChatResponse:
        """处理一次对话。
        
        实际情况中，这里会:
        1. 加载会话历史
        2. 调用 Agent 图 (graph.invoke)
        3. 保存会话历史
        4. 返回结果
        """
        import time
        start = time.time()
        
        # 会话管理
        if not session_id:
            session_id = f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(message)}"
        
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        
        self.sessions[session_id].append({"role": "user", "content": message})
        
        # 模拟 Agent 处理
        # 实际代码: result = self.graph.invoke({"messages": [...]})
        response_text = f"[Agent 回复] 收到你的消息: '{message[:50]}...' (会话: {session_id[:20]}...)"
        
        self.sessions[session_id].append({"role": "assistant", "content": response_text})
        
        duration = (time.time() - start) * 1000
        
        return ChatResponse(
            session_id=session_id,
            message=response_text,
            timestamp=datetime.now().isoformat(),
            tokens_used=len(message) // 4,  # 粗略估算
            duration_ms=round(duration, 2),
        )
    
    def get_history(self, session_id: str) -> list:
        """获取会话历史。"""
        return self.sessions.get(session_id, [])


# -----------------------------------------------------------
# 3. FastAPI 应用
# -----------------------------------------------------------

# 创建 FastAPI 实例
# Java 类比: SpringApplication.run(AgentServer.class, args)
app = FastAPI(
    title="Agent Learning Labs API",
    description="Agent 学习项目的 REST API 服务",
    version="1.0.0",
)

# CORS 中间件 — 允许跨域请求 (前端开发需要)
# Java 类比: @CrossOrigin(origins = "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 Agent 服务
agent_service = AgentService()


# -----------------------------------------------------------
# 4. API 路由
# -----------------------------------------------------------

@app.get("/", response_model=dict)
async def root():
    """API 根路径。"""
    return {
        "name": "Agent Learning Labs API",
        "docs": "/docs",
        "endpoints": {
            "health": "/health",
            "chat": "POST /chat",
            "history": "GET /history/{session_id}",
        },
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查端点。
    
    Java 类比: @GetMapping("/health") + HealthIndicator
    """
    return HealthResponse(
        status="healthy",
        version=agent_service.version,
        timestamp=datetime.now().isoformat(),
        model=agent_service.model,
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """聊天端点 — 核心 API。
    
    curl 示例:
    curl -X POST http://localhost:8000/chat \
      -H "Content-Type: application/json" \
      -d '{"message": "北京天气怎么样？"}'
    """
    try:
        response = agent_service.chat(
            message=request.message,
            session_id=request.session_id,
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 处理错误: {str(e)}")


@app.get("/history/{session_id}")
async def get_history(session_id: str):
    """获取会话历史。
    
    curl 示例:
    curl http://localhost:8000/history/session_xxx
    """
    history = agent_service.get_history(session_id)
    if not history:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"session_id": session_id, "messages": history}


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """删除会话。"""
    if session_id in agent_service.sessions:
        del agent_service.sessions[session_id]
        return {"status": "deleted", "session_id": session_id}
    raise HTTPException(status_code=404, detail="会话不存在")


# -----------------------------------------------------------
# 5. 启动服务
# -----------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("Agent Learning Labs API Server")
    print("=" * 60)
    print("启动地址: http://localhost:8000")
    print("API 文档: http://localhost:8000/docs")
    print("健康检查: http://localhost:8000/health")
    print("=" * 60)
    
    uvicorn.run(
        "fastapi_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # 开发模式: 代码改动自动重启
        log_level="info",
    )

"""
============================================================
动手实验建议:
1. 将 basic_graph.py 的 Agent 图集成到 AgentService.chat() 中
2. 添加流式响应: StreamingResponse + graph.astream()
3. 添加认证: API Key / JWT 认证中间件
4. 添加限流: slowapi 或自定义 rate limiter
5. 用 Docker 打包: docker build + docker run
6. iOS 开发者: 用 URLSession 或 Alamofire 调用这个 API
============================================================
"""
