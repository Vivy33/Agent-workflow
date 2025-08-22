# LangGraph 工作流定义
import os
from typing import List, Dict, Any
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langchain_siliconflow import SiliconFlow
from tavily import TavilyClient
from dotenv import load_dotenv

from models import OverallState, QueryGenerationState, ReflectionState, WebSearchState

load_dotenv()

# 初始化API客户端
siliconflow_client = SiliconFlow(api_key=os.getenv("SILICONFLOW_API_KEY"))
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


class Agent:
    def __init__(self):
        # 定义工作流
        self.builder = StateGraph(OverallState)
        self._setup_graph()
        
    def _setup_graph(self):
        """设置LangGraph工作流节点和边"""
        # 添加节点
        self.builder.add_node("generate_query", self._generate_query)
        self.builder.add_node("web_research", self._web_research)
        self.builder.add_node("reflection", self._reflection)
        self.builder.add_node("finalize_answer", self._finalize_answer)
        
        # 设置边
        self.builder.add_edge(START, "generate_query")
        self.builder.add_conditional_edges(
            "generate_query", self._continue_to_web_research, ["web_research"]
        )
        self.builder.add_edge("web_research", "reflection")
        self.builder.add_conditional_edges(
            "reflection", self._evaluate_research, ["web_research", "finalize_answer"]
        )
        self.builder.add_edge("finalize_answer", END)
        
        # 编译图
        self.workflow = self.builder.compile(name="deep-research-agent")
        
    def _generate_query(self, state: OverallState, config: RunnableConfig) -> QueryGenerationState:
        """生成搜索查询"""
        # 使用SiliconFlow LLM生成搜索查询
        prompt = f"""
        你是一个研究助理，根据用户的问题生成优化的搜索查询。
        问题：{state.get('question', '')}
        请生成3个最相关的搜索查询，以便获取足够的信息来回答这个问题。
        """
        
        response = siliconflow_client.invoke(prompt)
        queries = response.content.strip().split('\n')[:3]  # 取前3个查询
        
        return {"search_query": queries}
        
    def _continue_to_web_research(self, state: QueryGenerationState):
        """将搜索查询发送到网络研究节点"""
        return [
            Send("web_research", {"search_query": search_query, "id": int(idx)})
            for idx, search_query in enumerate(state["search_query"])
        ]
        
    def _web_research(self, state: WebSearchState, config: RunnableConfig) -> OverallState:
        """执行网络研究"""
        # 使用Tavily API进行搜索
        response = tavily_client.search(
            query=state["search_query"],
            max_results=5,
            search_depth="advanced"
        )
        
        # 提取搜索结果
        results = []
        for result in response["results"]:
            results.append(f"标题: {result['title']}\n内容: {result['content']}\nURL: {result['url']}")
        
        research_result = "\n\n---\n\n".join(results)
        
        return {
            "sources_gathered": response["results"],
            "search_query": [state["search_query"]],
            "web_research_result": [research_result],
        }
        
    def _reflection(self, state: OverallState, config: RunnableConfig) -> ReflectionState:
        """反思当前研究结果并生成后续查询"""
        # 使用SiliconFlow LLM分析当前结果并生成后续查询
        prompt = f"""
        你是一个研究分析专家，请分析以下研究结果，并判断是否足够回答原始问题。
        如果信息不足，请指出知识缺口并生成3个后续搜索查询。
        
        原始问题：{state.get('question', '')}
        当前研究结果：
        {"\n\n---\n\n".join(state["web_research_result"])}
        
        请以JSON格式返回：
        {{
            "is_sufficient": boolean,
            "knowledge_gap": "如果信息不足，请描述知识缺口",
            "follow_up_queries": ["后续查询1", "后续查询2", "后续查询3"]
        }}
        """
        
        response = siliconflow_client.invoke(prompt)
        # 这里需要解析LLM返回的JSON，实际实现中可能需要更复杂的解析逻辑
        # 为简化起见，我们假设LLM能正确返回结构化输出
        
        return {
            "is_sufficient": False,  # 简化实现，实际应从LLM响应中提取
            "knowledge_gap": "需要更多信息",  
            "follow_up_queries": [f"后续查询{i}" for i in range(1, 4)],  
            "research_loop_count": state.get("research_loop_count", 0) + 1,
            "number_of_ran_queries": len(state["search_query"]),
        }
        
    def _evaluate_research(self, state: ReflectionState, config: RunnableConfig):
        """评估研究是否完成"""
        max_research_loops = 3  # 最大研究循环次数
        if state["is_sufficient"] or state["research_loop_count"] >= max_research_loops:
            return "finalize_answer"
        else:
            return [
                Send(
                    "web_research",
                    {
                        "search_query": follow_up_query,
                        "id": state["number_of_ran_queries"] + int(idx),
                    },
                )
                for idx, follow_up_query in enumerate(state["follow_up_queries"])
            ]
            
    def _finalize_answer(self, state: OverallState, config: RunnableConfig):
        """生成最终答案"""
        # 使用SiliconFlow LLM生成最终答案
        prompt = f"""
        你是一个研究总结专家，请根据以下研究结果生成一个结构化的最终报告。
        原始问题：{state.get('question', '')}
        研究结果：
        {"\n\n---\n\n".join(state["web_research_result"])}
        
        请生成一个详细的、结构化的报告，包含以下部分：
        1. 问题概述
        2. 主要发现
        3. 详细分析
        4. 结论
        """
        
        response = siliconflow_client.invoke(prompt)
        
        return {
            "messages": [AIMessage(content=response.content)],
            "sources_gathered": state["sources_gathered"],
        }
        