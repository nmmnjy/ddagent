"""外部 API 客户端封装"""

import requests
from typing import Optional, Any
from loguru import logger

from config.exceptions import DDAgentException


class APIClient:
    """通用 API 客户端"""

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        headers: Optional[dict] = None,
        timeout: int = 30
    ):
        """
        初始化 API 客户端

        Args:
            base_url: 基础 URL
            api_key: API 密钥
            headers: 额外请求头
            timeout: 超时时间
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

        self.session = requests.Session()

        # 设置默认请求头
        self.session.headers.update({
            "User-Agent": "DDAgent/1.0",
            "Content-Type": "application/json",
            "Accept": "application/json"
        })

        if api_key:
            self.session.headers.update({"Authorization": f"Bearer {api_key}"})

        if headers:
            self.session.headers.update(headers)

        logger.info(f"API 客户端初始化：{self.base_url}")

    def request(
        self,
        method: str,
        path: str,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
        headers: Optional[dict] = None
    ) -> dict:
        """
        发送 HTTP 请求

        Args:
            method: HTTP 方法
            path: 路径
            params: 查询参数
            json: JSON 数据
            headers: 额外请求头

        Returns:
            响应数据
        """
        url = f"{self.base_url}/{path.lstrip('/')}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()

            if response.content:
                return response.json()
            return {}

        except requests.exceptions.Timeout:
            logger.error(f"请求超时：{url}")
            raise DDAgentException("请求超时")
        except requests.exceptions.RequestException as e:
            logger.error(f"请求失败：{e}")
            raise DDAgentException(f"请求失败：{str(e)}")

    def get(self, path: str, params: Optional[dict] = None) -> dict:
        """发送 GET 请求"""
        return self.request("GET", path, params=params)

    def post(
        self,
        path: str,
        json: Optional[dict] = None,
        params: Optional[dict] = None
    ) -> dict:
        """发送 POST 请求"""
        return self.request("POST", path, params=params, json=json)

    def put(
        self,
        path: str,
        json: Optional[dict] = None,
        params: Optional[dict] = None
    ) -> dict:
        """发送 PUT 请求"""
        return self.request("PUT", path, params=params, json=json)

    def delete(self, path: str, params: Optional[dict] = None) -> dict:
        """发送 DELETE 请求"""
        return self.request("DELETE", path, params=params)


class WeatherAPI:
    """天气 API 客户端（示例）"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初始化天气 API

        Args:
            api_key: API 密钥（如 OpenWeatherMap）
        """
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"

    def get_weather(self, city: str) -> Optional[dict]:
        """
        获取城市天气

        Args:
            city: 城市名

        Returns:
            天气信息
        """
        if not self.api_key:
            logger.warning("未配置天气 API 密钥")
            return None

        try:
            client = APIClient(self.base_url, api_key=self.api_key)
            data = client.get("/weather", params={"q": city, "appid": self.api_key})

            return {
                "city": data.get("name"),
                "temperature": data.get("main", {}).get("temp") - 273.15,
                "description": data.get("weather", [{}])[0].get("description"),
                "humidity": data.get("main", {}).get("humidity")
            }
        except Exception as e:
            logger.error(f"获取天气失败：{e}")
            return None


# 工厂函数
def create_api_client(
    base_url: str,
    api_key: Optional[str] = None,
    **kwargs
) -> APIClient:
    """创建 API 客户端"""
    return APIClient(base_url, api_key, **kwargs)
