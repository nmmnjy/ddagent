"""浏览器自动化工具"""

import asyncio
from typing import Optional
from playwright.async_api import async_playwright, Page, Browser
from loguru import logger

from config.settings import settings
from tools.base import Tool, ToolInput, ToolResult


class BrowserNavigateInput(ToolInput):
    """浏览器导航输入"""
    url: str
    wait_until: str = "domcontentloaded"


class BrowserNavigateTool(Tool):
    """浏览器导航工具"""

    name = "browser_navigate"
    description = "使用浏览器打开网页"
    input_schema = BrowserNavigateInput

    def execute(self, url: str, wait_until: str = "domcontentloaded") -> ToolResult:
        try:
            result = asyncio.run(self._navigate(url, wait_until))
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"浏览器导航失败：{e}")
            return ToolResult.fail(str(e))

    async def _navigate(self, url: str, wait_until: str) -> dict:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=settings.browser_headless
            )
            page = await browser.new_page()
            await page.goto(url, wait_until=wait_until, timeout=settings.browser_timeout)

            result = {
                "url": page.url,
                "title": await page.title(),
                "status": "success"
            }

            await browser.close()
            return result


class BrowserScreenshotInput(ToolInput):
    """浏览器截图输入"""
    url: str
    output_path: Optional[str] = None
    full_page: bool = False


class BrowserScreenshotTool(Tool):
    """浏览器截图工具"""

    name = "browser_screenshot"
    description = "对网页进行截图"
    input_schema = BrowserScreenshotInput

    def execute(
        self,
        url: str,
        output_path: Optional[str] = None,
        full_page: bool = False
    ) -> ToolResult:
        try:
            result = asyncio.run(self._screenshot(url, output_path, full_page))
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"浏览器截图失败：{e}")
            return ToolResult.fail(str(e))

    async def _screenshot(
        self,
        url: str,
        output_path: Optional[str],
        full_page: bool
    ) -> dict:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.browser_headless)
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded")

            screenshot = await page.screenshot(
                path=output_path,
                full_page=full_page
            )

            result = {
                "url": url,
                "output_path": output_path,
                "size": len(screenshot) if screenshot else 0
            }

            await browser.close()
            return result


class BrowserExtractInput(ToolInput):
    """浏览器内容提取输入"""
    url: str
    selector: Optional[str] = None


class BrowserExtractTool(Tool):
    """浏览器内容提取工具"""

    name = "browser_extract"
    description = "从网页中提取内容"
    input_schema = BrowserExtractInput

    def execute(self, url: str, selector: Optional[str] = None) -> ToolResult:
        try:
            result = asyncio.run(self._extract(url, selector))
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"浏览器内容提取失败：{e}")
            return ToolResult.fail(str(e))

    async def _extract(self, url: str, selector: Optional[str]) -> dict:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.browser_headless)
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded")

            if selector:
                elements = await page.query_selector_all(selector)
                content = []
                for el in elements:
                    text = await el.text_content()
                    content.append(text.strip() if text else "")
                content = [c for c in content if c]
            else:
                content = await page.content()

            result = {
                "url": url,
                "title": await page.title(),
                "content": content[:5000] if isinstance(content, str) else content
            }

            await browser.close()
            return result


class BrowserClickInput(ToolInput):
    """浏览器点击输入"""
    url: str
    selector: str


class BrowserClickTool(Tool):
    """浏览器点击工具"""

    name = "browser_click"
    description = "在网页上点击元素"
    input_schema = BrowserClickInput

    def execute(self, url: str, selector: str) -> ToolResult:
        try:
            result = asyncio.run(self._click(url, selector))
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"浏览器点击失败：{e}")
            return ToolResult.fail(str(e))

    async def _click(self, url: str, selector: str) -> dict:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.browser_headless)
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded")

            await page.click(selector)
            await page.wait_for_load_state()

            result = {
                "url": page.url,
                "clicked": selector,
                "status": "success"
            }

            await browser.close()
            return result


class BrowserFillInput(ToolInput):
    """浏览器填写输入"""
    url: str
    selector: str
    value: str


class BrowserFillTool(Tool):
    """浏览器填写表单工具"""

    name = "browser_fill"
    description = "在网页表单中填写内容"
    input_schema = BrowserFillInput

    def execute(self, url: str, selector: str, value: str) -> ToolResult:
        try:
            result = asyncio.run(self._fill(url, selector, value))
            return ToolResult.ok(data=result)
        except Exception as e:
            logger.error(f"浏览器填写失败：{e}")
            return ToolResult.fail(str(e))

    async def _fill(self, url: str, selector: str, value: str) -> dict:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.browser_headless)
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded")

            await page.fill(selector, value)

            result = {
                "url": url,
                "filled": selector,
                "value": value,
                "status": "success"
            }

            await browser.close()
            return result


def register_browser_tools() -> None:
    """注册所有浏览器工具"""
    from tools.base import ToolRegistry

    ToolRegistry.register(BrowserNavigateTool())
    ToolRegistry.register(BrowserScreenshotTool())
    ToolRegistry.register(BrowserExtractTool())
    ToolRegistry.register(BrowserClickTool())
    ToolRegistry.register(BrowserFillTool())
