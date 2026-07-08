# MCP-Based AI Agent Backend Service

基于 MCP (Model Context Protocol) 架构的企业级 AI 智能体后端服务，采用 LangChain 生态和 LangGraph 状态机编排。

## 🎯 项目亮点

- **MCP 协议架构**: 工具能力完全解耦为独立服务，支持 HTTP/SSE 传输
- **LangGraph 状态机**: 智能体核心使用 StateGraph 进行多步工作流编排
- **生产级工程化**: 虚拟环境隔离、版本锁定、Bearer Token 鉴权、健康检查
- **完整 RAG 流程**: 爬取 → 清洗 → 分块 → 向量化 → 检索

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Agent Core (LangGraph)                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  StateGraph: LLM → Tool Router → Result Summarizer  │   │
│  └─────────────────────────────────────────────────────┘   │
│                           │                                 │
│         ┌────────────────┼────────────────┐                 │
│         ▼                ▼                ▼                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   LLM Client│  │ MCP Client  │  │   Memory    │         │
│  │  Qwen3.7-plus│  │MultiServer │  │  Messages   │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
└─────────────────────────────────────────────────────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   RAG Server    │ │ Crawler Server  │ │   HTTP/SSE      │
│  search_knowledge│ │ crawl_web_content│ │   Transport     │
│  add_document   │ │                 │ │  Bearer Auth    │
│  crawl_and_add  │ └─────────────────┘ └─────────────────┘
│  list_documents │
│  delete_document│
└─────────────────┘
```

## 📦 功能模块

### Agent Core (`agent/`)
- **LangGraph Agent**: StateGraph 编排的智能体引擎
- **MCP Client**: MultiServerMCPClient 管理多个远程工具服务
- **LLM Config**: 阿里云百炼 Qwen3.7-plus 大模型配置

### RAG MCP Server (`servers/rag_mcp_server.py`)
- `search_knowledge_base`: 基于余弦相似度的知识库检索
- `add_document`: 向知识库添加文档
- `crawl_and_add`: 爬取网页并自动入库
- `list_documents`: 列出所有文档
- `delete_document`: 删除指定文档

### Crawler MCP Server (`servers/crawler_mcp_server.py`)
- `crawl_web_content`: 真实网页抓取与内容清洗

## 📂 目录结构

```
├── .venv/                    # Python 3.12 虚拟环境
├── agent/                    # 智能体核心
│   ├── __init__.py
│   ├── agent_core.py         # LangGraph StateGraph 编排
│   ├── llm_config.py         # 大模型初始化配置
│   └── mcp_client.py         # MCP 多服务客户端
├── servers/                  # MCP Server 集群
│   ├── rag_mcp_server.py     # RAG 检索服务 (端口 8001)
│   └── crawler_mcp_server.py # 网页爬虫服务 (端口 8002)
├── requirements.txt          # 精确版本锁定依赖
└── README.md                 # 项目文档
```

## ⚙️ 环境配置

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DASHSCOPE_API_KEY` | 阿里云百炼 API Key | **必填** |
| `DASHSCOPE_BASE_URL` | API 基础地址 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `MCP_AUTH_TOKEN` | MCP 服务鉴权 Token | `default-token-12345` |
| `RAG_SERVER_URL` | RAG 服务地址 | `http://localhost:8001/sse` |
| `CRAWLER_SERVER_URL` | 爬虫服务地址 | `http://localhost:8002/sse` |

### 安装依赖

```powershell
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt
```

## 🚀 启动服务

**终端 1 - RAG Server**:
```powershell
.\.venv\Scripts\python.exe servers\rag_mcp_server.py
```
服务地址: `http://localhost:8001`

**终端 2 - Crawler Server**:
```powershell
.\.venv\Scripts\python.exe servers\crawler_mcp_server.py
```
服务地址: `http://localhost:8002`

**终端 3 - AI Agent**:
```powershell
.\.venv\Scripts\python.exe -m agent.agent_core
```

## 💬 使用示例

```
User: 使用 search_knowledge_base 搜索 RAG
Agent: 从知识库中检索到相关文档...

User: 使用 crawl_and_add 爬取 https://example.com 并保存
Agent: 已成功爬取网页，共分块 2 个，文档ID：['doc_abc123', 'doc_def456']

User: 使用 list_documents 列出所有文档
Agent: 知识库中共有 10 条文档...

User: 使用 delete_document 删除 doc_abc123
Agent: 文档已成功删除
```

## 🔧 核心技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.12 | 运行环境 |
| langchain-core | 0.3.36 | 核心抽象与工具 |
| langchain-openai | 0.2.10 | OpenAI 兼容 API |
| langgraph | 0.2.36 | 状态机编排 |
| langchain-mcp-adapters | 0.0.5 | MCP 协议适配 |
| fastapi | 0.115.0 | HTTP 服务框架 |
| uvicorn | 0.31.0 | ASGI 服务器 |
| requests | 2.32.3 | HTTP 请求 |
| beautifulsoup4 | 4.12.3 | HTML 解析 |

## 📝 设计原则

1. **工具解耦**: 所有外部能力封装为独立 MCP Server
2. **协议标准**: 使用 HTTP/SSE 传输，支持流式通信
3. **状态管理**: LangGraph StateGraph 管理对话状态
4. **容错设计**: 网络超时、鉴权失败等异常捕获
5. **防死循环**: 设置 max_iterations 防止无限调用

## 📄 License

MIT License
