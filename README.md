# DeepResearch Agent Workflow

这是一个对DeepResearch的复刻，支持通过搜索引擎对信息检索并生成报告，展示引用来源

## 架构图
<img src="./agent.png" title="Agent Flow" alt="Agent Flow" width="50%">

## 展示 - 目前还没有实现在总结中，展示段落的引用来源，可以再添加几个agent负责做文章段落的reference，最后在总结后添加评估agent，负责总结是否合乎用户问题
<img src="./app.png" title="APP Flow" alt="APP Flow" width="50%">


## 功能特点

- 基于LangGraph构建reAct机制的workflow，引入了query node、web_search、research reflection、writer多角色
- 使用 Tavily Search API 进行网络搜索
- 使用 LLM 进行内容生成和分析
- 在reflection node引入reAct流程，保证research质量
- 支持tracing，可以展示研究过程中的中间结果，如：input、output、event
- 支持展示reference，防止幻觉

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

服务将在 `http://localhost:8001` 上运行。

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


## 开发指南

1. 修改 `src/agent.py` 中的 `_generate_query`、`_web_research`、`_reflection` 和 `_finalize_answer` 方法来调整工作流逻辑
2. 在 `src/models.py` 中添加或修改数据模型
3. 在 `src/tools.py` 中添加新的工具函数
4. `query node、web_search`使用较小的模型；`research reflection、writer`使用较大的模型。保证最终质量
