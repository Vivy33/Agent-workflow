from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class ResearchState(str, Enum):
    """研究状态枚举"""
    IDLE = "idle"
    SEARCHING = "searching"
    ANALYZING = "analyzing"
    SYNTHESIZING = "synthesizing"
    COMPLETE = "complete"
    ERROR = "error"


class SearchQuery(BaseModel):
    """搜索查询模型"""
    query: str = Field(..., description="搜索关键词")
    max_results: int = Field(default=5, description="最大返回结果数")
    search_depth: str = Field(default="basic", description="搜索深度：basic或advanced")
    include_domains: Optional[List[str]] = Field(None, description="限定搜索域名")
    exclude_domains: Optional[List[str]] = Field(None, description="排除搜索域名")


class SearchResult(BaseModel):
    """搜索结果模型"""
    title: str = Field(..., description="搜索结果标题")
    url: str = Field(..., description="搜索结果URL")
    content: str = Field(..., description="搜索结果摘要内容")
    score: float = Field(..., description="相关性分数")
    published_date: Optional[str] = Field(None, description="发布日期")


class ResearchQuestion(BaseModel):
    """研究问题模型"""
    id: str = Field(..., description="问题唯一标识")
    question: str = Field(..., description="研究问题")
    context: Optional[str] = Field(None, description="问题背景")
    priority: int = Field(default=1, description="问题优先级")


class ResearchStep(BaseModel):
    """研究步骤模型"""
    id: str = Field(..., description="步骤ID")
    step_type: str = Field(..., description="步骤类型：search、analyze、synthesize")
    description: str = Field(..., description="步骤描述")
    search_query: Optional[SearchQuery] = Field(None, description="搜索查询")
    search_results: Optional[List[SearchResult]] = Field(None, description="搜索结果")
    analysis_result: Optional[str] = Field(None, description="分析结果")
    status: str = Field(default="pending", description="步骤状态")


class ResearchTask(BaseModel):
    """研究任务模型"""
    id: str = Field(..., description="任务唯一标识")
    title: str = Field(..., description="任务标题")
    description: str = Field(..., description="任务描述")
    questions: List[ResearchQuestion] = Field(default_factory=list, description="研究问题列表")
    state: ResearchState = Field(default=ResearchState.IDLE, description="当前状态")
    steps: List[ResearchStep] = Field(default_factory=list, description="研究步骤")
    final_report: Optional[str] = Field(None, description="最终研究报告")
    created_at: str = Field(..., description="创建时间")
    updated_at: Optional[str] = Field(None, description="更新时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")


class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str = Field(..., description="消息角色：user、assistant、system")
    content: str = Field(..., description="消息内容")
    timestamp: str = Field(..., description="时间戳")


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息")
    task_id: Optional[str] = Field(None, description="关联任务ID")
    history: List[ChatMessage] = Field(default_factory=list, description="历史消息")


class ChatResponse(BaseModel):
    """聊天响应模型"""
    message: str = Field(..., description="助手回复")
    task_id: Optional[str] = Field(None, description="关联任务ID")
    state: Optional[ResearchState] = Field(None, description="当前研究状态")


class QueryList(BaseModel):
    query: List[str] = Field(
        description="用于网络研究的搜索查询列表"
    )
    rationale: str = Field(
        description="对这些查询与研究主题相关性的简要解释"
    )


class Reflection(BaseModel):
    is_sufficient: bool = Field(
        description="提供的摘要是否足以回答用户的问题"
    )
    knowledge_gap: str = Field(
        description="对缺失或需要澄清的信息的描述"
    )
    follow_up_queries: List[str] = Field(
        description="用于解决知识缺口的后续查询列表"
    )


class TracingStep(BaseModel):
    """Tracing步骤模型"""
    step_name: str = Field(..., description="步骤名称")
    input: Dict[str, Any] = Field(..., description="输入数据")
    output: Dict[str, Any] = Field(..., description="输出数据")
    event: str = Field(..., description="事件描述")


class TracingData(BaseModel):
    """Tracing数据模型"""
    steps: List[TracingStep] = Field(default_factory=list, description="Tracing步骤列表")


# 为Agent工作流定义的状态模型
class OverallState(BaseModel):
    """整体状态模型"""
    question: str = Field(..., description="研究问题")
    max_research_loops: int = Field(default=3, description="最大研究循环次数")
    research_loop_count: int = Field(default=0, description="当前研究循环次数")
    search_query: List[str] = Field(default_factory=list, description="搜索查询列表")
    web_research_result: List[str] = Field(default_factory=list, description="网络研究结果")
    sources_gathered: List[Dict[str, Any]] = Field(default_factory=list, description="收集的来源")
    messages: List[Dict[str, Any]] = Field(default_factory=list, description="消息列表")
    is_sufficient: bool = Field(default=False, description="研究是否足够")


class QueryGenerationState(BaseModel):
    """查询生成状态模型"""
    search_query: List[str] = Field(..., description="生成的搜索查询列表")


class WebSearchState(BaseModel):
    """网络搜索状态模型"""
    search_query: str = Field(..., description="搜索查询")
    id: int = Field(..., description="查询ID")


class ReflectionState(BaseModel):
    """反思状态模型"""
    is_sufficient: bool = Field(..., description="研究是否足够")
    knowledge_gap: str = Field(..., description="知识缺口")
    follow_up_queries: List[str] = Field(..., description="后续查询列表")
    research_loop_count: int = Field(..., description="研究循环次数")
    number_of_ran_queries: int = Field(..., description="已运行的查询数量")