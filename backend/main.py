import os
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

from src.agent import Agent
from src.models import ChatRequest, ChatResponse, ResearchTask, ResearchState

# 加载环境变量
load_dotenv()

# 初始化FastAPI应用
app = FastAPI(title="DeepResearch Agent", version="1.0.0")

# 初始化Agent
agent = Agent()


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
    try:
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
        final_state = agent.workflow.invoke(initial_state)
        
        # 提取最终答案和来源
        answer = final_state["messages"][-1].content if final_state["messages"] else "未能生成答案"
        sources = final_state.get("sources_gathered", [])
        
        return ResearchResponse(answer=answer, sources=sources)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"研究过程中发生错误: {str(e)}")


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
    uvicorn.run(app, host="0.0.0.0", port=8000)