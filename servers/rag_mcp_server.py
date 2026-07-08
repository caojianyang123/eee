import os
import json
import uuid
from datetime import datetime
from mcp.server.fastmcp import FastMCP
import chromadb
from chromadb.config import Settings

AUTH_TOKEN = os.environ.get("MCP_AUTH_TOKEN", "default-token-12345")
PORT = int(os.environ.get("PORT", 8001))
CHROMA_DB_PATH = os.environ.get("CHROMA_DB_PATH", "./chroma_db")

server = FastMCP(
    name="RAG Knowledge Base Server",
    instructions="知识库检索与文档管理",
    port=PORT
)

client = chromadb.PersistentClient(
    path=CHROMA_DB_PATH,
    settings=Settings(
        anonymized_telemetry=False,
        allow_reset=True
    )
)

collection = client.get_or_create_collection("knowledge_base")

DEFAULT_DOCUMENTS = [
    {
        "id": "doc_001",
        "content": "RAG（检索增强生成）是一种人工智能技术，它将信息检索与生成式AI相结合。RAG的工作原理分为三个步骤：1) 检索：当用户提问时，系统首先在外部知识库中搜索相关信息；2) 增强：将检索到的信息与用户问题结合，形成增强的提示；3) 生成：将增强后的提示输入大语言模型，生成基于事实的准确回答。",
        "metadata": {"category": "rag", "title": "RAG基础概念"}
    },
    {
        "id": "doc_002",
        "content": "LangChain是一个用于构建AI应用的框架，它提供了一系列工具和组件，包括文档加载器、文本分割器、向量存储、检索器、大语言模型集成等。LangChain的核心概念包括：Chain（链式调用）、Agent（智能体）、Memory（记忆）和Tool（工具）。",
        "metadata": {"category": "langchain", "title": "LangChain框架"}
    },
    {
        "id": "doc_003",
        "content": "LangGraph是LangChain的状态图编排库，用于构建复杂的多步骤AI工作流。它支持循环、条件分支、并行执行等高级功能。LangGraph的核心组件包括：StateGraph（状态图）、Node（节点）、Edge（边）和Checkpointer（检查点）。",
        "metadata": {"category": "langgraph", "title": "LangGraph状态图"}
    },
    {
        "id": "doc_004",
        "content": "MCP（Model Context Protocol）是一个用于连接AI模型和外部工具的协议。它允许将工具能力封装为独立的服务，通过标准化的接口与AI模型通信。MCP支持多种传输协议，包括HTTP/SSE和stdio。",
        "metadata": {"category": "mcp", "title": "MCP协议"}
    },
    {
        "id": "doc_005",
        "content": "向量数据库是用于存储和检索向量嵌入的专用数据库。常用的向量数据库包括Chroma、Milvus、Pinecone、FAISS等。向量检索基于余弦相似度，能够快速找到与查询向量最相似的向量。",
        "metadata": {"category": "vector_db", "title": "向量数据库"}
    },
    {
        "id": "doc_006",
        "content": "大语言模型（LLM）是基于Transformer架构的深度学习模型，能够理解和生成自然语言。常见的LLM包括GPT、Qwen（通义千问）、Llama、Mistral等。LLM的应用场景包括聊天机器人、文本生成、代码生成、数据分析等。",
        "metadata": {"category": "llm", "title": "大语言模型"}
    },
    {
        "id": "doc_007",
        "content": "Python是一种高级编程语言，广泛用于AI和机器学习领域。Python的优势包括：丰富的库生态（NumPy、Pandas、TensorFlow、PyTorch等）、简洁的语法、跨平台支持和强大的社区支持。",
        "metadata": {"category": "python", "title": "Python编程语言"}
    },
    {
        "id": "doc_008",
        "content": "机器学习是人工智能的一个分支，它使计算机能够从数据中学习而无需明确编程。机器学习的主要类型包括：监督学习、无监督学习、强化学习和半监督学习。常用的机器学习算法包括：线性回归、决策树、随机森林、神经网络等。",
        "metadata": {"category": "ml", "title": "机器学习"}
    }
]


def init_default_documents():
    """
    初始化默认文档到向量数据库。
    """
    try:
        existing_ids = set(collection.get()["ids"])
        new_docs = []
        new_ids = []
        new_metadatas = []
        
        for doc in DEFAULT_DOCUMENTS:
            if doc["id"] not in existing_ids:
                new_docs.append(doc["content"])
                new_ids.append(doc["id"])
                new_metadatas.append(doc["metadata"])
        
        if new_docs:
            collection.add(
                documents=new_docs,
                ids=new_ids,
                metadatas=new_metadatas
            )
            print(f"初始化了 {len(new_docs)} 条文档到知识库")
    except Exception as e:
        print(f"初始化文档失败: {e}")


init_default_documents()


@server.tool(
    name="search_knowledge_base",
    description="搜索知识库中与查询相关的文档"
)
async def search_knowledge_base(query: str, top_k: int = 5) -> str:
    """
    搜索知识库中与查询相关的文档。
    
    参数:
        query: 搜索查询字符串
        top_k: 返回结果数量（默认：5）
    
    返回:
        JSON字符串，包含搜索结果列表（文档ID、内容、元数据、相似度分数）
    """
    try:
        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        search_results = []
        for i in range(len(results["ids"][0])):
            search_results.append({
                "id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "relevance_score": float(results["distances"][0][i])
            })
        
        return json.dumps({
            "query": query,
            "results": search_results,
            "total_found": len(search_results),
            "success": True
        }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "query": query,
            "results": [],
            "error": str(e),
            "success": False
        }, ensure_ascii=False)


@server.tool(
    name="add_document",
    description="向知识库中添加新文档"
)
async def add_document(content: str, title: str = "", category: str = "") -> str:
    """
    向知识库中添加新文档。
    
    参数:
        content: 文档内容
        title: 文档标题（可选）
        category: 文档分类（可选）
    
    返回:
        JSON字符串，包含添加结果和文档ID
    """
    try:
        doc_id = f"doc_{uuid.uuid4().hex[:8]}"
        metadata = {
            "title": title if title else f"Document {doc_id}",
            "category": category if category else "uncategorized",
            "added_at": datetime.now().isoformat()
        }
        
        collection.add(
            documents=[content],
            ids=[doc_id],
            metadatas=[metadata]
        )
        
        return json.dumps({
            "id": doc_id,
            "title": metadata["title"],
            "category": metadata["category"],
            "added_at": metadata["added_at"],
            "success": True
        }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "error": str(e),
            "success": False
        }, ensure_ascii=False)


@server.tool(
    name="list_documents",
    description="列出知识库中的所有文档"
)
async def list_documents(category: str = "") -> str:
    """
    列出知识库中的所有文档。
    
    参数:
        category: 按分类筛选（可选）
    
    返回:
        JSON字符串，包含文档列表
    """
    try:
        results = collection.get()
        
        docs = []
        for i in range(len(results["ids"])):
            metadata = results["metadatas"][i]
            if category and metadata.get("category") != category:
                continue
            docs.append({
                "id": results["ids"][i],
                "title": metadata.get("title", ""),
                "category": metadata.get("category", ""),
                "added_at": metadata.get("added_at", ""),
                "content_preview": results["documents"][i][:100] + "..." if len(results["documents"][i]) > 100 else results["documents"][i]
            })
        
        return json.dumps({
            "documents": docs,
            "total": len(docs),
            "success": True
        }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "error": str(e),
            "success": False
        }, ensure_ascii=False)


@server.tool(
    name="delete_document",
    description="从知识库中删除文档"
)
async def delete_document(doc_id: str) -> str:
    """
    从知识库中删除文档。
    
    参数:
        doc_id: 文档ID
    
    返回:
        JSON字符串，包含删除结果
    """
    try:
        collection.delete(ids=[doc_id])
        
        return json.dumps({
            "id": doc_id,
            "deleted": True,
            "success": True
        }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "error": str(e),
            "success": False
        }, ensure_ascii=False)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8001))
    server.run(transport="sse")
