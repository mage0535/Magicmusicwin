import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


class MCPResponse:
    def __init__(
        self, success: bool, result: Optional[dict] = None, error: Optional[str] = None
    ):
        self.success = success
        self.result = result
        self.error = error


class MCPClient(ABC):
    def __init__(self, name: str, config: dict[str, Any]) -> None:
        self.name = name
        self.config = config
        self._initialized = False
        self._protocol_version = "2024-11-05"

    @abstractmethod
    async def connect(self) -> bool:
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        pass

    @abstractmethod
    async def call_tool(self, tool_name: str, arguments: dict) -> MCPResponse:
        pass

    @abstractmethod
    async def list_tools(self) -> list[dict]:
        pass

    async def initialize(self) -> bool:
        if self._initialized:
            return True

        result = await self._send_request(
            "initialize",
            {
                "protocolVersion": self._protocol_version,
                "capabilities": {},
                "clientInfo": {
                    "name": "MagicMusic",
                    "version": "0.0.1",
                },
            },
        )

        if result and result.get("result"):
            self._initialized = True
            logger.info("MCP '%s' 初始化成功", self.name)
            return True

        logger.error("MCP '%s' 初始化失败", self.name)
        return False

    async def _send_request(self, method: str, params: dict) -> Optional[dict]:
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params,
        }
        return await self._send_json(request)

    @abstractmethod
    async def _send_json(self, request: dict) -> Optional[dict]:
        pass


class StdioMCPClient(MCPClient):
    async def connect(self) -> bool:
        command = self.config.get("command", "")
        args = json.loads(self.config.get("args", "[]"))

        if not command:
            logger.error("STDIO MCP 缺少 command 配置")
            return False

        try:
            self._process = await asyncio.create_subprocess_exec(
                command,
                *args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=json.loads(self.config.get("env_vars", "{}")),
            )
            logger.info("STDIO MCP '%s' 进程启动成功", self.name)
            return True
        except Exception as e:
            logger.error("STDIO MCP '%s' 启动失败: %s", self.name, e)
            return False

    async def disconnect(self) -> None:
        if hasattr(self, "_process"):
            self._process.terminate()
            await self._process.wait()
            logger.info("STDIO MCP '%s' 已终止", self.name)

    async def call_tool(self, tool_name: str, arguments: dict) -> MCPResponse:
        response = await self._send_request(
            "tools/call",
            {"name": tool_name, "arguments": arguments},
        )
        if not response:
            return MCPResponse(success=False, error="无响应")

        if "error" in response:
            return MCPResponse(
                success=False, error=response["error"].get("message", "未知错误")
            )

        if "result" in response:
            return MCPResponse(success=True, result=response["result"])

        return MCPResponse(success=False, error="无效响应格式")

    async def list_tools(self) -> list[dict]:
        response = await self._send_request("tools/list", {})
        if response and response.get("result"):
            return response["result"].get("tools", [])
        return []

    async def _send_json(self, request: dict) -> Optional[dict]:
        try:
            # 验证请求数据结构
            if not isinstance(request, dict):
                logger.error("STDIO MCP: 请求必须是字典类型")
                return None

            # 限制请求大小，防止过大请求
            request_json = json.dumps(request) + "\n"
            if len(request_json) > 1024 * 1024:  # 1MB 限制
                logger.error("STDIO MCP: 请求数据过大")
                return None

            if hasattr(self, "_process") and self._process.stdin:
                self._process.stdin.write(request_json.encode("utf-8"))
                await self._process.stdin.drain()

                # 设置适当的超时时间
                try:
                    response_line = await asyncio.wait_for(
                        self._process.stdout.readline(),
                        timeout=30.0,  # 30秒超时
                    )
                    response_json = response_line.decode("utf-8").strip()

                    if not response_json:
                        logger.error("STDIO MCP: 接收到空响应")
                        return None

                    # 限制响应大小
                    if len(response_json) > 1024 * 1024:  # 1MB 限制
                        logger.error("STDIO MCP: 响应数据过大")
                        return None

                    return json.loads(response_json)
                except asyncio.TimeoutError:
                    logger.error("STDIO MCP: 请求超时")
                    return None
            else:
                logger.error("STDIO MCP: 进程未初始化或 stdin 不可用")
                return None
        except json.JSONDecodeError as e:
            logger.error("STDIO MCP: JSON 解析失败: %s", e)
            return None
        except Exception as e:
            logger.error("STDIO MCP 请求失败: %s", e)
            return None


class HTTPMCPClient(MCPClient):
    def __init__(self, name: str, config: dict[str, Any]) -> None:
        super().__init__(name, config)
        self._url = self.config.get("url", "")
        self._headers = json.loads(self.config.get("headers", "{}"))
        self._headers["Content-Type"] = "application/json"

    async def connect(self) -> bool:
        if not self._url:
            logger.error("HTTP MCP 缺少 url 配置")
            return False

        try:
            from urllib.parse import urlparse

            result = urlparse(self._url)
            if not result.scheme or not result.netloc:
                logger.error("HTTP MCP URL 格式无效: %s", self._url)
                return False
            return True
        except Exception as e:
            logger.error("HTTP MCP URL 验证失败: %s", e)
            return False

    async def disconnect(self) -> None:
        pass

    async def call_tool(self, tool_name: str, arguments: dict) -> MCPResponse:
        response = await self._send_request(
            "tools/call",
            {"name": tool_name, "arguments": arguments},
        )
        if not response:
            return MCPResponse(success=False, error="无响应")

        if "error" in response:
            return MCPResponse(
                success=False, error=response["error"].get("message", "未知错误")
            )

        if "result" in response:
            return MCPResponse(success=True, result=response["result"])

        return MCPResponse(success=False, error="无效响应格式")

    async def list_tools(self) -> list[dict]:
        response = await self._send_request("tools/list", {})
        if response and response.get("result"):
            return response["result"].get("tools", [])
        return []

    async def _send_json(self, request: dict) -> Optional[dict]:
        try:
            request_json = json.dumps(request).encode("utf-8")
            req = Request(self._url, data=request_json, headers=self._headers)

            with urlopen(req, timeout=30) as resp:
                response_data = resp.read().decode("utf-8")
                return json.loads(response_data)
        except Exception as e:
            logger.error("HTTP MCP 请求失败: %s", e)
            return None
