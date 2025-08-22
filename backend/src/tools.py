import os
from typing import List, Dict, Any
from tavily import TavilyClient
from langchain_siliconflow import SiliconFlow
from dotenv import load_dotenv

load_dotenv()

# 初始化API客户端
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
siliconflow_client = SiliconFlow(api_key=os.getenv("SILICONFLOW_API_KEY"))


def tavily_search(query: str, max_results: int = 5) -> Dict[str, Any]:
    """使用Tavily API进行搜索
    
    Args:
        query: 搜索查询
        max_results: 最大返回结果数
        
    Returns:
        包含搜索结果的字典
    """
    try:
        response = tavily_client.search(
            query=query,
            max_results=max_results,
            search_depth="advanced"
        )
        return response
    except Exception as e:
        return {"error": str(e), "results": []}


def siliconflow_invoke(prompt: str, model: str = "Qwen/Qwen2-7B-Instruct") -> str:
    """使用SiliconFlow LLM生成文本
    
    Args:
        prompt: 输入提示
        model: 使用的模型,做deepresearch最好用大一点的模型,保证搜索效果和质量
        
    Returns:
        生成的文本
    """
    try:
        response = siliconflow_client.invoke(prompt, model=model)
        return response.content
    except Exception as e:
        return f"Error: {str(e)}"