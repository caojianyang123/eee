import os
import json
import re
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

AUTH_TOKEN = os.environ.get("MCP_AUTH_TOKEN", "default-token-12345")
PORT = int(os.environ.get("PORT", 8002))

USER_AGENT = "MCP-Crawler/1.0 (Python requests)"

server = FastMCP(
    name="Web Crawler Server",
    instructions="抓取网页内容并提取结构化正文",
    port=PORT
)


def clean_text(text: str) -> str:
    """
    清洗文本内容，去除多余空白字符。
    
    参数:
        text: 原始文本
        
    返回:
        清洗后的文本
    """
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    return text


async def fetch_web_page(url: str, timeout: int = 10) -> dict:
    """
    真实爬取网页内容。
    
    参数:
        url: 要爬取的网址
        timeout: 请求超时时间（默认：10秒）
        
    返回:
        包含网页内容的字典
    """
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=timeout, verify=False)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        title = soup.title.string.strip() if soup.title else f"Page at {url}"
        
        content_divs = soup.find_all(['article', 'div', 'main'], class_=[
            re.compile(r'content|article|main|body|post|text', re.I),
        ])
        
        if content_divs:
            content = content_divs[0].get_text()
        else:
            content = soup.get_text()
        
        content = clean_text(content)
        
        meta_description = ""
        meta_tag = soup.find('meta', attrs={'name': 'description'})
        if meta_tag:
            meta_description = meta_tag.get('content', '')
        
        word_count = len(content)
        
        return {
            "url": url,
            "title": title,
            "body": content,
            "metadata": {
                "source": "real_crawl",
                "status_code": response.status_code,
                "content_length": len(response.text),
                "word_count": word_count,
                "description": meta_description,
                "crawled_at": datetime.now().isoformat(),
                "encoding": response.encoding
            },
            "success": True
        }
        
    except requests.exceptions.Timeout:
        return {
            "url": url,
            "title": f"Page at {url}",
            "body": f"爬取超时：请求 {url} 超过 {timeout} 秒未响应",
            "metadata": {"source": "error", "error": "timeout", "crawled_at": datetime.now().isoformat()},
            "success": False
        }
    except requests.exceptions.RequestException as e:
        return {
            "url": url,
            "title": f"Page at {url}",
            "body": f"爬取失败：{str(e)}",
            "metadata": {"source": "error", "error": str(e), "crawled_at": datetime.now().isoformat()},
            "success": False
        }


@server.tool(
    name="crawl_web_content",
    description="抓取网页内容并提取结构化正文"
)
async def crawl_web_content(url: str, extract_body: bool = True) -> str:
    """
    抓取网页内容并提取结构化正文。
    
    参数:
        url: 要抓取的网址
        extract_body: 是否提取正文内容（默认：True）
    
    返回:
        JSON字符串，包含URL、标题、清洗后的正文内容和元数据
    """
    result = await fetch_web_page(url)
    
    if not extract_body:
        result["body"] = ""
    
    return json.dumps(result, ensure_ascii=False)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8002))
    server.run(transport="sse")
