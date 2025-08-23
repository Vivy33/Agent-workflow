import os
import asyncio
from typing import List, Dict, Any, AsyncGenerator
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.config import RunnableConfig
from langgraph.graph import StateGraph, END
from .models import OverallState, QueryGenerationState, WebSearchState, ReflectionState, TracingData, TracingStep
from langchain_siliconflow import ChatSiliconFlow
from tavily import TavilyClient

# 初始化 SiliconFlow 客户端
siliconflow_api_key = os.getenv("SILICONFLOW_API_KEY")
if not siliconflow_api_key:
    raise ValueError("SILICONFLOW_API_KEY 环境变量未设置")

# 使用自定义的API基地址
siliconflow_client = ChatSiliconFlow(
    model="Qwen/Qwen2-7B-Instruct",
    api_key=siliconflow_api_key,
    base_url="https://api.siliconflow.cn/v1"
)

def init_tavily_client():
    """初始化Tavily客户端"""
    try:
        tavily_api_key = os.getenv("TAVILY_API_KEY")
        print(f"TAVILY_API_KEY from env: {tavily_api_key}")
        if not tavily_api_key:
            raise ValueError("TAVILY_API_KEY 环境变量未设置")
        return TavilyClient(api_key=tavily_api_key)
    except Exception as e:
        print(f"初始化Tavily客户端时出错: {e}")
        return None

# 定义系统提示词
SYSTEM_PROMPT = """你是一个专业的研究助理，能够进行深入的网络研究并提供准确的信息。请始终以客观、中立的语调回答问题，并确保引用可靠来源。"""

# 定义提示词模板
query_generation_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """基于以下研究主题生成3个搜索查询：
主题：{question}

请确保查询涵盖主题的不同方面，并使用精确的关键词以获得最相关的结果。""")
])

web_research_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """基于以下搜索查询进行网络研究：
查询：{query}

请提供简洁、准确的摘要，突出最重要的信息。""")
])

reflection_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """基于以下研究结果，评估是否已充分回答原始问题：
原始问题：{question}
研究结果：{web_research_result}

请提供以下信息：
1. 研究结果是否足以回答问题？
2. 如果存在知识缺口，请简要描述。
3. 如果需要进一步研究，请提供3个后续查询。""")
])

final_answer_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="messages"),
    ("human", """基于以上对话和研究结果，提供对原始问题的最终回答：
问题：{question}

请确保回答全面、准确，并引用相关来源。""")
])


class Agent:
    """研究代理类"""
    def __init__(self, max_research_loops: int = 3):
        """初始化研究代理"""
        self.max_research_loops = max_research_loops
        self.tracing_data = TracingData()
        # 初始化 Tavily 客户端
        self.tavily_client = init_tavily_client()
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """构建LangGraph工作流"""
        workflow = StateGraph(OverallState)
        
        # 添加节点
        workflow.add_node("generate_query", self.generate_query)
        workflow.add_node("web_research", self.web_research)
        workflow.add_node("reflection", self.reflection)
        workflow.add_node("finalize_answer", self.finalize_answer)
        
        # 设置入口点
        workflow.set_entry_point("generate_query")
        
        # 添加边
        workflow.add_edge("generate_query", "web_research")
        workflow.add_conditional_edges(
            "reflection",
            self._route_after_reflection,
            {
                "continue": "generate_query",
                "end": "finalize_answer"
            }
        )
        workflow.add_edge("web_research", "reflection")
        workflow.add_edge("finalize_answer", END)
        
        return workflow.compile()
    
    def _route_after_reflection(self, state: OverallState) -> str:
        """根据反思结果决定下一步"""
        # 记录路由决策的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="route_after_reflection",
            input={"state": state.dict()},
            output={"decision": "continue" if state.research_loop_count < self.max_research_loops and not state.is_sufficient else "end"},
            event="Routing decision based on reflection and loop count"
        ))
        
        if state.research_loop_count < self.max_research_loops and not state.is_sufficient:
            return "continue"
        else:
            return "end"
    
    async def generate_query(self, state: OverallState) -> Dict[str, Any]:
        """生成搜索查询"""
        # 记录输入的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="generate_query",
            input={"question": state.question},
            output={},
            event="Starting query generation"
        ))
        
        # 准备提示词
        prompt = query_generation_prompt.format_messages(question=state.question)
        
        # 调用模型
        response = await siliconflow_client.ainvoke(prompt)
        content = response.content
        
        # 打印模型响应内容用于调试
        print(f"模型响应内容: {content}")
        
        # 解析查询
        queries = self._parse_queries(content)
        
        # 打印解析后的查询用于调试
        print(f"解析后的查询: {queries}")
        
        # 记录输出的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="generate_query",
            input={},
            output={"queries": queries},
            event="Query generation completed"
        ))
        
        return {"search_query": queries}
    
    async def web_research(self, state: OverallState) -> Dict[str, Any]:
        """进行网络研究"""
        # 记录输入的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="web_research",
            input={"queries": state.search_query},
            output={},
            event="Starting web research"
        ))
        
        research_results = []
        sources = []
        
        # 使用Tavily API进行真实的网络搜索
        if self.tavily_client is not None:
            for i, query in enumerate(state.search_query):
                try:
                    # 调用Tavily API
                    response = self.tavily_client.search(query=query, max_results=3, search_depth="advanced")
                    
                    # 处理搜索结果
                    for result in response.get("results", []):
                        content = result.get("content", "")
                        url = result.get("url", "")
                        title = result.get("title", f"搜索结果 {i+1}")
                        
                        if content:
                            research_results.append(content)
                            sources.append({
                                "query": query,
                                "url": url,
                                "title": title
                            })
                except Exception as e:
                    print(f"搜索查询'{query}'时出错: {e}")
                    # 如果API调用失败，使用模拟结果
                    result = f"这是关于'{query}'的模拟搜索结果。在实际应用中，这里会调用网络搜索API。"
                    research_results.append(result)
                    sources.append({
                        "query": query,
                        "url": f"http://example.com/search?q={query}",
                        "title": f"搜索结果 {i+1}"
                    })
        else:
            # 如果Tavily客户端未初始化，使用模拟结果
            for i, query in enumerate(state.search_query):
                result = f"这是关于'{query}'的模拟搜索结果。在实际应用中，这里会调用网络搜索API。"
                research_results.append(result)
                sources.append({
                    "query": query,
                    "url": f"http://example.com/search?q={query}",
                    "title": f"搜索结果 {i+1}"
                })
        
        # 记录输出的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="web_research",
            input={},
            output={"results": research_results, "sources": sources},
            event="Web research completed"
        ))
        
        return {
            "web_research_result": research_results,
            "sources_gathered": sources
        }
    
    async def reflection(self, state: OverallState) -> Dict[str, Any]:
        """反思研究结果"""
        # 记录输入的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="reflection",
            input={"question": state.question, "results": state.web_research_result},
            output={},
            event="Starting reflection"
        ))
        
        # 准备提示词
        prompt = reflection_prompt.format_messages(
            question=state.question,
            web_research_result="\n".join(state.web_research_result)
        )
        
        # 调用模型
        response = await siliconflow_client.ainvoke(prompt)
        content = response.content
        
        # 解析反思结果
        reflection_data = self._parse_reflection(content)
        
        # 更新研究循环计数
        research_loop_count = state.research_loop_count + 1
        
        # 记录输出的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="reflection",
            input={},
            output={"reflection": reflection_data, "loop_count": research_loop_count},
            event="Reflection completed"
        ))
        
        return {
            "is_sufficient": reflection_data["is_sufficient"],
            "knowledge_gap": reflection_data["knowledge_gap"],
            "follow_up_queries": reflection_data["follow_up_queries"],
            "research_loop_count": research_loop_count
        }
    
    async def finalize_answer(self, state: OverallState) -> Dict[str, Any]:
        """生成最终答案"""
        # 记录输入的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="finalize_answer",
            input={"question": state.question, "results": state.web_research_result, "sources": state.sources_gathered},
            output={},
            event="Starting final answer generation"
        ))
        
        # 准备对话历史
        messages = [
            HumanMessage(content=state.question),
            AIMessage(content="\n".join(state.web_research_result))
        ]
        
        # 准备提示词
        prompt = final_answer_prompt.format_messages(
            messages=messages,
            question=state.question
        )
        
        # 调用模型
        response = await siliconflow_client.ainvoke(prompt)
        final_answer = response.content
        
        # 记录输出的追踪数据
        self.tracing_data.steps.append(TracingStep(
            step_name="finalize_answer",
            input={},
            output={"answer": final_answer},
            event="Final answer generation completed"
        ))
        
        return {"messages": [AIMessage(content=final_answer)]}
    
    def _parse_queries(self, content: str) -> List[str]:
        """解析查询生成结果"""
        # 解析以数字序号开头的查询格式
        lines = content.strip().split('\n')
        queries = []
        for line in lines:
            stripped_line = line.strip()
            if stripped_line:
                # 匹配以数字+点开头的行（如'1.'、'2.'等）
                if stripped_line.startswith(tuple(f'{i}.' for i in range(1, 10))):
                    # 提取数字后面的内容
                    query = stripped_line.split('.', 1)[1].strip()
                    if query:
                        queries.append(query)
                # 匹配"搜索查询X:"或"搜索查询X："格式（支持半角和全角冒号）
                elif '搜索查询' in stripped_line and (':' in stripped_line or '：' in stripped_line):
                    # 分割字符串，支持半角和全角冒号
                    if ':' in stripped_line:
                        query = stripped_line.split(':', 1)[1].strip()
                    else:
                        query = stripped_line.split('：', 1)[1].strip()
                    if query:
                        queries.append(query)
                # 匹配直接引用的查询（如"查询内容"）
                elif stripped_line.startswith('"') and stripped_line.endswith('"'):
                    query = stripped_line[1:-1].strip()
                    if query:
                        queries.append(query)
        # 确保返回唯一的查询，并限制最大数量为5
        unique_queries = list(dict.fromkeys(queries))
        return unique_queries[:5]
    
    def _parse_reflection(self, content: str) -> Dict[str, Any]:
        """解析反思结果"""
        # 这是一个简化的解析器，实际应用中可能需要更复杂的解析逻辑
        lines = content.strip().split('\n')
        is_sufficient = False
        knowledge_gap = ""
        follow_up_queries = []
        
        for line in lines:
            if "研究结果是否足以回答问题" in line:
                is_sufficient = "是" in line or "足够" in line
            elif "知识缺口" in line:
                knowledge_gap = line.replace("知识缺口：", "").strip()
            elif "后续查询" in line:
                queries = line.replace("后续查询：", "").strip()
                follow_up_queries = [q.strip() for q in queries.split(',') if q.strip()]
        
        return {
            "is_sufficient": is_sufficient,
            "knowledge_gap": knowledge_gap,
            "follow_up_queries": follow_up_queries[:3]  # 最多返回3个查询
        }
    
    async def research(self, question: str) -> AsyncGenerator[Dict[str, Any], None]:
        """执行研究任务"""
        # 重置追踪数据
        self.tracing_data = TracingData()
        
        # 初始化状态
        initial_state = OverallState(
            question=question,
            max_research_loops=self.max_research_loops
        )
        
        # 执行工作流
        async for output in self.graph.astream(initial_state, config=RunnableConfig(recursion_limit=50)):
            yield output
        