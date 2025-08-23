import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

from src.agent import Agent
from src.models import ChatRequest, ChatResponse, ResearchTask, ResearchState, TracingData

# 加载环境变量
load_dotenv()
print(f"TAVILY_API_KEY from env: {os.getenv('TAVILY_API_KEY')}")
print(f"SILICONFLOW_API_KEY from env: {os.getenv('SILICONFLOW_API_KEY')}")

# 初始化FastAPI应用
app = FastAPI(title="DeepResearch Agent", version="1.0.0")

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有HTTP头
)

# 初始化Agent
global_agent = None


class ResearchRequest(BaseModel):
    question: str
    max_loops: int = 3


class ResearchResponse(BaseModel):
    answer: str
    sources: List[dict]
    task_id: Optional[str] = None


@app.post("/research", response_model=ResearchResponse)
async def research(request: ResearchRequest):
    """执行深度研究任务"""
    global global_agent
    try:
        # 初始化Agent
        global_agent = Agent()
        
        # 初始化状态
        initial_state = {
            "question": request.question,
            "max_research_loops": request.max_loops,
            "research_loop_count": 0,
            "search_query": [],
            "web_research_result": [],
            "sources_gathered": [],
            "messages": [],
        }
        
        # 运行agent工作流
        final_state = await global_agent.graph.ainvoke(initial_state)
        
        # 提取最终答案和来源
        answer = final_state["messages"][-1].content if final_state["messages"] else "未能生成答案"
        sources = final_state.get("sources_gathered", [])
        
        return ResearchResponse(answer=answer, sources=sources)
    except Exception as e:
        import traceback
        error_detail = f"研究过程中发生错误: {str(e)}"
        print(f"{error_detail}\n{traceback.format_exc()}")
        
        # 特定错误类型的处理
        if "AuthenticationError" in str(e) and "Api key is invalid" in str(e):
            raise HTTPException(status_code=500, detail="SiliconFlow API密钥无效，请检查您的API密钥是否正确")
        
        raise HTTPException(status_code=500, detail=error_detail)


@app.get("/tracing", response_model=TracingData)
async def get_tracing_data():
    """获取tracing数据"""
    global global_agent
    # 返回实际的agent tracing数据
    if global_agent is not None:
        return global_agent.tracing_data
    else:
        return TracingData()


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """聊天接口"""
    try:
        # 这里可以实现更复杂的聊天逻辑
        # 目前简化为直接返回消息
        return ChatResponse(
            message=f"收到消息: {request.message}",
            task_id=request.task_id,
            state=ResearchState.IDLE
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"聊天过程中发生错误: {str(e)}")


@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)