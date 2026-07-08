import os
import json
import uuid
from datetime import datetime
from mcp.server.fastmcp import FastMCP

AUTH_TOKEN = os.environ.get("MCP_AUTH_TOKEN", "default-token-12345")
PORT = int(os.environ.get("PORT", 8001))

server = FastMCP(
    name="RAG Knowledge Base Server",
    instructions="知识库检索与文档管理，支持爬虫结果自动入库",
    port=PORT
)

documents = {}
document_embeddings = {}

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


def dot_product(vec1: dict, vec2: dict) -> float:
    result = 0.0
    for key, val in vec1.items():
        if key in vec2:
            result += val * vec2[key]
    return result


def norm(vec: dict) -> float:
    return sum(v * v for v in vec.values()) ** 0.5


def cosine_similarity(vec1: dict, vec2: dict) -> float:
    n1 = norm(vec1)
    n2 = norm(vec2)
    if n1 == 0 or n2 == 0:
        return 0.0
    return dot_product(vec1, vec2) / (n1 * n2)


def text_to_bag_of_words(text: str) -> dict:
    words = text.lower().split()
    bag = {}
    for word in words:
        clean_word = ''.join(c for c in word if c.isalnum())
        if clean_word:
            bag[clean_word] = bag.get(clean_word, 0) + 1
    return bag


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list:
    chunks = []
    text = text.strip()
    while len(text) > chunk_size:
        chunk = text[:chunk_size]
        last_period = chunk.rfind('。')
        if last_period > chunk_size - 150:
            chunk = text[:last_period + 1]
        chunks.append(chunk.strip())
        text = text[len(chunk) - overlap:]
    if text:
        chunks.append(text.strip())
    return chunks


def init_default_documents():
    for doc in DEFAULT_DOCUMENTS:
        if doc["id"] not in documents:
            documents[doc["id"]] = {
                "content": doc["content"],
                "metadata": doc["metadata"]
            }
            document_embeddings[doc["id"]] = text_to_bag_of_words(doc["content"])
    print(f"初始化了 {len(documents)} 条文档到知识库")


init_default_documents()


@server.tool(
    name="search_knowledge_base",
    description="搜索知识库中与查询相关的文档"
)
async def search_knowledge_base(query: str, top_k: int = 5) -> str:
    try:
        query_vec = text_to_bag_of_words(query)
        
        scores = []
        for doc_id, doc in documents.items():
            doc_vec = document_embeddings.get(doc_id, {})
            similarity = cosine_similarity(query_vec, doc_vec)
            scores.append((doc_id, similarity))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        
        search_results = []
        for doc_id, similarity in scores[:top_k]:
            doc = documents[doc_id]
            search_results.append({
                "id": doc_id,
                "content": doc["content"],
                "metadata": doc["metadata"],
                "relevance_score": round(similarity, 4)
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
    try:
        doc_id = f"doc_{uuid.uuid4().hex[:8]}"
        metadata = {
            "title": title if title else f"Document {doc_id}",
            "category": category if category else "uncategorized",
            "added_at": datetime.now().isoformat()
        }
        
        documents[doc_id] = {
            "content": content,
            "metadata": metadata
        }
        document_embeddings[doc_id] = text_to_bag_of_words(content)
        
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
    name="crawl_and_add",
    description="爬取网页并自动存入知识库"
)
async def crawl_and_add(url: str, title: str = "", category: str = "crawled") -> str:
    """
    爬取网页内容并自动清洗、分块后存入知识库。
    
    参数:
        url: 要爬取的网页URL
        title: 文档标题（可选，默认使用网页标题）
        category: 文档分类（默认：crawled）
    
    返回:
        JSON字符串，包含爬取和入库结果
    """
    try:
        import requests
        from bs4 import BeautifulSoup
        
        headers = {
            "User-Agent": "MCP-Crawler/1.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        }
        
        response = requests.get(url, headers=headers, timeout=10, verify=False)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        page_title = soup.title.string.strip() if soup.title else url
        
        content_divs = soup.find_all(['article', 'div', 'main'], class_=[
            'content', 'article', 'main', 'body', 'post', 'text'
        ])
        
        if content_divs:
            raw_content = content_divs[0].get_text()
        else:
            raw_content = soup.get_text()
        
        cleaned_content = ' '.join(raw_content.split())
        
        if not title:
            title = page_title
        
        chunks = chunk_text(cleaned_content, chunk_size=500, overlap=100)
        
        added_ids = []
        for i, chunk in enumerate(chunks):
            chunk_title = f"{title} - Part {i+1}" if len(chunks) > 1 else title
            result = await add_document(chunk, chunk_title, category)
            result_json = json.loads(result)
            if result_json.get("success"):
                added_ids.append(result_json.get("id"))
        
        return json.dumps({
            "url": url,
            "title": title,
            "category": category,
            "total_chunks": len(chunks),
            "added_ids": added_ids,
            "success": True
        }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "url": url,
            "error": str(e),
            "success": False
        }, ensure_ascii=False)


@server.tool(
    name="list_documents",
    description="列出知识库中的所有文档"
)
async def list_documents(category: str = "") -> str:
    try:
        docs = []
        for doc_id, doc in documents.items():
            metadata = doc["metadata"]
            if category and metadata.get("category") != category:
                continue
            docs.append({
                "id": doc_id,
                "title": metadata.get("title", ""),
                "category": metadata.get("category", ""),
                "added_at": metadata.get("added_at", ""),
                "content_preview": doc["content"][:100] + "..." if len(doc["content"]) > 100 else doc["content"]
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
    try:
        if doc_id in documents:
            del documents[doc_id]
            if doc_id in document_embeddings:
                del document_embeddings[doc_id]
            return json.dumps({
                "id": doc_id,
                "deleted": True,
                "success": True
            }, ensure_ascii=False)
        else:
            return json.dumps({
                "error": f"Document {doc_id} not found",
                "success": False
            }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "error": str(e),
            "success": False
        }, ensure_ascii=False)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8001))
    server.run(transport="sse")
