"""Web 搜索和抓取工具"""

import requests
from typing import Optional
from bs4 import BeautifulSoup
from loguru import logger

from tools.base import Tool, ToolInput, ToolResult


class HttpGetInput(ToolInput):
    """HTTP GET 输入"""
    url: str
    timeout: int = 10
    headers: Optional[dict] = None


class HttpGetTool(Tool):
    """HTTP GET 请求工具"""

    name = "http_get"
    description = "发送 HTTP GET 请求"
    input_schema = HttpGetInput

    def execute(
        self,
        url: str,
        timeout: int = 10,
        headers: Optional[dict] = None
    ) -> ToolResult:
        try:
            default_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            if headers:
                default_headers.update(headers)

            response = requests.get(url, timeout=timeout, headers=default_headers)
            response.raise_for_status()

            result = {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "content": response.text,
                "url": response.url
            }

            logger.info(f"GET {url} - 状态码：{response.status_code}")
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"HTTP GET 失败：{e}")
            return ToolResult.fail(str(e))


class WebScrapeInput(ToolInput):
    """网页抓取输入"""
    url: str
    selector: Optional[str] = None
    extract_links: bool = False


class WebScrapeTool(Tool):
    """网页内容抓取工具"""

    name = "web_scrape"
    description = "抓取网页内容"
    input_schema = WebScrapeInput

    def execute(
        self,
        url: str,
        selector: Optional[str] = None,
        extract_links: bool = False
    ) -> ToolResult:
        try:
            default_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, timeout=10, headers=default_headers)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # 提取标题
            title = soup.title.string if soup.title else ""

            # 提取主要内容
            if selector:
                elements = soup.select(selector)
                content = "\n".join([el.get_text(strip=True) for el in elements])
            else:
                # 提取文章主体
                article = soup.find("article") or soup.find("main") or soup.find("body")
                content = article.get_text(strip=True) if article else ""

            result = {
                "url": url,
                "title": title,
                "content": content[:5000]  # 限制长度
            }

            # 提取链接
            if extract_links:
                links = []
                for link in soup.find_all("a", href=True):
                    links.append({
                        "text": link.get_text(strip=True),
                        "href": link["href"]
                    })
                result["links"] = links[:50]  # 限制数量

            logger.info(f"抓取网页：{url}")
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"网页抓取失败：{e}")
            return ToolResult.fail(str(e))


class WebSearchInput(ToolInput):
    """Web 搜索输入（使用 DuckDuckGo HTML 接口）"""
    query: str
    num_results: int = 5


class WebSearchTool(Tool):
    """Web 搜索工具"""

    name = "web_search"
    description = "在互联网上搜索信息"
    input_schema = WebSearchInput

    def execute(
        self,
        query: str,
        num_results: int = 5
    ) -> ToolResult:
        try:
            # 使用 DuckDuckGo HTML 搜索
            search_url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            response = requests.get(search_url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            results = []

            for result in soup.select(".result")[:num_results]:
                title_el = result.select_one(".result__title")
                snippet_el = result.select_one(".result__snippet")
                url_el = result.select_one(".result__url")

                if title_el and snippet_el:
                    results.append({
                        "title": title_el.get_text(strip=True),
                        "snippet": snippet_el.get_text(strip=True),
                        "url": url_el.get_text(strip=True) if url_el else ""
                    })

            logger.info(f"搜索 '{query}' 找到 {len(results)} 条结果")
            return ToolResult.ok(data={"query": query, "results": results})
        except Exception as e:
            logger.error(f"搜索失败：{e}")
            return ToolResult.fail(str(e))


def register_web_tools() -> None:
    """注册所有 Web 工具"""
    from tools.base import ToolRegistry

    ToolRegistry.register(HttpGetTool())
    ToolRegistry.register(WebScrapeTool())
    ToolRegistry.register(WebSearchTool())
