# -*- coding: utf-8 -*-

import asyncio
import aiohttp
from typing import Optional, Dict, Any, Union
import json
from src.util.logger_config import app_logger


class HttpClientWrapper:
    """HTTP客户端包装类"""

    def __init__(self, timeout: int = 30, max_retries: int = 3,
                 pool_size: int = 10, keepalive_timeout: int = 30):
        """
        初始化HTTP客户端

        Args:
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            pool_size: 连接池大小
            keepalive_timeout: 连接保持时间
        """
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.max_retries = max_retries
        self.pool_size = pool_size
        self.keepalive_timeout = keepalive_timeout
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.create_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close_session()

    async def create_session(self):
        """创建HTTP会话（带连接池配置）"""
        if self.session is None or self.session.closed:
            connector = aiohttp.TCPConnector(
                limit=self.pool_size,
                keepalive_timeout=self.keepalive_timeout
            )
            self.session = aiohttp.ClientSession(
                timeout=self.timeout,
                connector=connector
            )
            app_logger.info(f"HTTP session created with pool size: {self.pool_size}")

    async def close_session(self):
        """关闭HTTP会话"""
        if self.session and not self.session.closed:
            await self.session.close()
            app_logger.info("HTTP session closed")

    async def execute_async(
            self,
            url: str,
            method: str = "GET",
            data: Optional[Union[Dict, str]] = None,
            headers: Optional[Dict[str, str]] = None,
            **kwargs
    ) -> Optional[str]:
        """
        执行异步HTTP请求

        Args:
            url: 请求URL
            method: HTTP方法
            data: 请求数据
            headers: 请求头
            **kwargs: 其他参数

        Returns:
            响应文本内容或None
        """
        if not self.session:
            await self.create_session()

        for attempt in range(self.max_retries):
            try:
                # 处理请求数据
                request_data = None
                if data:
                    if isinstance(data, dict):
                        request_data = json.dumps(data)
                        headers = headers or {}
                        headers['Content-Type'] = 'application/json'
                    else:
                        request_data = str(data)

                app_logger.debug(f"Executing {method} request to {url}, attempt {attempt + 1}")

                async with self.session.request(
                        method=method.upper(),
                        url=url,
                        data=request_data,
                        headers=headers,
                        **kwargs
                ) as response:
                    response.raise_for_status()
                    result = await response.text()
                    app_logger.debug(f"Request successful, status: {response.status}")
                    return result

            except aiohttp.ClientError as e:
                app_logger.warning(f"HTTP request failed (attempt {attempt + 1}): {str(e)}")
                if attempt == self.max_retries - 1:
                    app_logger.error(f"HTTP request failed after {self.max_retries} attempts: {str(e)}")
                    raise
                await asyncio.sleep(2 ** attempt)  # 指数退避

            except Exception as e:
                app_logger.error(f"Unexpected error during HTTP request: {str(e)}")
                raise

        return None


class HttpUtil:
    """HTTP工具类"""

    @staticmethod
    async def get(
            url: str,
            headers: Optional[Dict[str, str]] = None,
            timeout: int = 30
    ) -> Optional[str]:
        """
        发送GET请求

        Args:
            url: 请求URL
            headers: 请求头
            timeout: 超时时间

        Returns:
            响应文本或None
        """
        async with HttpClientWrapper(timeout=timeout) as client:
            return await client.execute_async(url, "GET", headers=headers)

    @staticmethod
    async def post(
            url: str,
            data: Optional[Union[Dict, str]] = None,
            headers: Optional[Dict[str, str]] = None,
            timeout: int = 30
    ) -> Optional[str]:
        """
        发送POST请求

        Args:
            url: 请求URL
            data: 请求数据
            headers: 请求头
            timeout: 超时时间

        Returns:
            响应文本或None
        """
        async with HttpClientWrapper(timeout=timeout) as client:
            return await client.execute_async(url, "POST", data=data, headers=headers)

    @staticmethod
    async def put(
            url: str,
            data: Optional[Union[Dict, str]] = None,
            headers: Optional[Dict[str, str]] = None,
            timeout: int = 30
    ) -> Optional[str]:
        """
        发送PUT请求

        Args:
            url: 请求URL
            data: 请求数据
            headers: 请求头
            timeout: 超时时间

        Returns:
            响应文本或None
        """
        async with HttpClientWrapper(timeout=timeout) as client:
            return await client.execute_async(url, "PUT", data=data, headers=headers)

    @staticmethod
    async def delete(
            url: str,
            headers: Optional[Dict[str, str]] = None,
            timeout: int = 30
    ) -> Optional[str]:
        """
        发送DELETE请求

        Args:
            url: 请求URL
            headers: 请求头
            timeout: 超时时间

        Returns:
            响应文本或None
        """
        async with HttpClientWrapper(timeout=timeout) as client:
            return await client.execute_async(url, "DELETE", headers=headers)
