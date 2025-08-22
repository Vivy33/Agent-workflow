# DeepResearch Agent Workflow

这是一个模仿 `gemini-fullstack-langgraph-quickstart` 架构设计的深度研究代理工作流，使用 Tavily Search API 和 SiliconFlow 的 API 来实现。

## 功能特点

- 基于 LangGraph 的工作流设计
- 使用 Tavily Search API 进行网络搜索
- 使用 SiliconFlow 的 LLM 进行内容生成和分析
- 支持多轮研究循环，直到获得足够信息
- 提供结构化的研究报告和来源引用

## 项目结构

```
Agent-workflow/
├── backend/
│   ├── .env
│   ├── main.py
│   ├── requirements.txt
│   └── src/
│       ├── agent.py
│       ├── models.py
│       ├── state.py
│       └── tools.py
├── docker-compose.yml
└── frontend/
    ├── Dockerfile
    ├── package.json
    └── src/
        └── App.tsx
```

## 环境配置

1. 在 `backend/.env` 文件中配置以下环境变量：
   - `TAVILY_API_KEY`: https://app.tavily.com/home
   - `SILICONFLOW_API_KEY`: https://www.siliconflow.cn/

## 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

## 运行服务

```bash
cd backend
python main.py
```

服务将在 `http://localhost:8000` 上运行。

## API 接口

### 执行深度研究

```bash
POST /research

{
  "question": "要研究的问题",
  "max_loops": 3
}
```

### 聊天接口

```bash
POST /chat

{
  "message": "用户消息",
  "task_id": "可选任务ID",
  "history": []
}
```

### 健康检查

```bash
GET /health
```

## 工作流说明

1. **查询生成**：根据用户问题生成优化的搜索查询
2. **网络研究**：使用 Tavily API 并行执行多个搜索查询
3. **结果分析**：分析搜索结果，判断是否足够回答问题
4. **迭代研究**：如果信息不足，生成后续查询并重复研究过程
5. **报告生成**：整合所有信息生成结构化的研究报告

## 开发指南

1. 修改 `src/agent.py` 中的 `_generate_query`、`_web_research`、`_reflection` 和 `_finalize_answer` 方法来调整工作流逻辑
2. 在 `src/models.py` 中添加或修改数据模型
3. 在 `src/tools.py` 中添加新的工具函数

## 许可证

[MIT](LICENSE)