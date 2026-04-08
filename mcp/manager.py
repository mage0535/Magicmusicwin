import logging

from db.models import MCPConfig
from mcp.client import StdioMCPClient, HTTPMCPClient

logger = logging.getLogger(__name__)


class MCPManager:
    def __init__(self, db_manager) -> None:
        from mcp.store import MCPStore

        self._store = MCPStore(db_manager)
        self._clients: dict[str, object] = {}

    def load_all_configs(self) -> list[MCPConfig]:
        return self._store.get_all()

    def load_enabled_configs(self) -> list[MCPConfig]:
        return self._store.get_enabled()

    async def start_client(self, config: MCPConfig) -> bool:
        # 验證配置參數
        if not config.name or len(config.name) > 255:
            logger.error("MCP 配置名稱無效或過長")
            return False

        if config.name in self._clients:
            logger.warning("MCP '%s' 已经运行", config.name)
            return True

        # 驗證傳輸類型
        if config.transport_type not in ("stdio", "http", "websocket"):
            logger.error("不支持的传输类型: %s", config.transport_type)
            return False

        # 驗證並清理客戶端配置
        client_config = {
            "command": str(config.command) if config.command else "",
            "args": str(config.args) if config.args else "[]",
            "url": str(config.url) if config.url else "",
            "headers": str(config.headers) if config.headers else "{}",
            "env_vars": str(config.env_vars) if config.env_vars else "{}",
        }

        # 防止路徑遍歷攻擊或命令注入
        import os

        if config.transport_type == "stdio":
            command_path = client_config["command"]
            if command_path:
                # 驗證命令路徑安全
                if (
                    ".." in command_path
                    or command_path.startswith("/")
                    or ":" in command_path[:3]
                ):
                    logger.error("檢測到潛在路徑遍歷或命令注入嘗試: %s", command_path)
                    return False
                client = StdioMCPClient(config.name, client_config)
        elif config.transport_type in ("http", "websocket"):
            url = client_config["url"]
            if url:
                # 驗證 URL 格式
                from urllib.parse import urlparse

                parsed = urlparse(url)
                if not all([parsed.scheme in ("http", "https"), parsed.netloc]):
                    logger.error("無效的 URL 格式: %s", url)
                    return False
            client = HTTPMCPClient(config.name, client_config)
        else:
            logger.error("不支持的传输类型: %s", config.transport_type)
            return False

        try:
            if not await client.connect():
                logger.error("MCP '%s' 连接失败", config.name)
                return False

            if not await client.initialize():
                logger.error("MCP '%s' 初始化失败", config.name)
                await client.disconnect()
                return False

            self._clients[config.name] = client
            logger.info("MCP '%s' 启动成功", config.name)
            return True
        except Exception as e:
            logger.error("啟動 MCP 客戶端時發生異常: %s", e)
            return False

    async def stop_client(self, name: str) -> bool:
        if name not in self._clients:
            logger.warning("MCP '%s' 未运行", name)
            return False

        client = self._clients[name]
        await client.disconnect()
        del self._clients[name]
        logger.info("MCP '%s' 已停止", name)
        return True

    async def stop_all_clients(self) -> None:
        for name in list(self._clients.keys()):
            await self.stop_client(name)

    async def call_tool(self, name: str, tool_name: str, arguments: dict) -> dict:
        if name not in self._clients:
            raise ValueError(f"MCP '{name}' 未运行")

        client = self._clients[name]
        response = await client.call_tool(tool_name, arguments)

        if response.success:
            return {
                "success": True,
                "result": response.result,
            }
        else:
            return {
                "success": False,
                "error": response.error,
            }

    async def list_tools(self, name: str) -> list[dict]:
        if name not in self._clients:
            raise ValueError(f"MCP '{name}' 未运行")

        client = self._clients[name]
        return await client.list_tools()

    def get_client(self, name: str):
        return self._clients.get(name)
