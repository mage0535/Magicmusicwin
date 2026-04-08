import logging
from typing import Optional

from db.database import DatabaseManager
from db.models import MCPConfig

logger = logging.getLogger(__name__)


class MCPStore:
    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    def _row_to_mcp(self, row: dict) -> MCPConfig:
        return MCPConfig(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            transport_type=row["transport_type"],
            command=row["command"],
            args=row["args"],
            url=row["url"],
            headers=row["headers"],
            env_vars=row["env_vars"],
            is_default=bool(row["is_default"]),
            enabled=bool(row["enabled"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def get_all(self) -> list[MCPConfig]:
        with self._db.get_connection() as conn:
            rows = conn.execute("SELECT * FROM mcp_configs ORDER BY name").fetchall()
            return [self._row_to_mcp(dict(row)) for row in rows]

    def get_by_name(self, name: str) -> Optional[MCPConfig]:
        # 验證輸入參數
        if not isinstance(name, str) or len(name) > 255:
            logger.warning("無效的 MCP 配置名稱: 長度超過限制或類型錯誤")
            return None

        with self._db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM mcp_configs WHERE name = ?", (name,)
            ).fetchone()
            if row:
                return self._row_to_mcp(dict(row))
            return None

    def get_enabled(self) -> list[MCPConfig]:
        with self._db.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM mcp_configs WHERE enabled = 1 ORDER BY name"
            ).fetchall()
            return [self._row_to_mcp(dict(row)) for row in rows]

    def create(self, config: MCPConfig) -> int:
        data = {
            "name": config.name,
            "description": config.description,
            "transport_type": config.transport_type,
            "command": config.command,
            "args": config.args,
            "url": config.url,
            "headers": config.headers,
            "env_vars": config.env_vars,
            "is_default": 1 if config.is_default else 0,
            "enabled": 1 if config.enabled else 0,
        }
        return self._db.insert("mcp_configs", data)

    def update(self, config: MCPConfig) -> int:
        if config.id is None:
            raise ValueError("MCPConfig id 不能为空")

        data = {
            "name": config.name,
            "description": config.description,
            "transport_type": config.transport_type,
            "command": config.command,
            "args": config.args,
            "url": config.url,
            "headers": config.headers,
            "env_vars": config.env_vars,
            "is_default": 1 if config.is_default else 0,
            "enabled": 1 if config.enabled else 0,
            "updated_at": config.updated_at,
        }

        with self._db.get_connection() as conn:
            result = conn.execute(
                """
                UPDATE mcp_configs
                SET name = :name, description = :description,
                    transport_type = :transport_type, command = :command,
                    args = :args, url = :url, headers = :headers,
                    env_vars = :env_vars, is_default = :is_default,
                    enabled = :enabled, updated_at = :updated_at
                WHERE id = :id
                """,
                {"id": config.id, **data},
            ).rowcount
            return result

    def delete(self, id: int) -> int:
        with self._db.get_connection() as conn:
            result = conn.execute(
                "DELETE FROM mcp_configs WHERE id = ?", (id,)
            ).rowcount
            return result

    def set_enabled(self, id: int, enabled: bool) -> int:
        with self._db.get_connection() as conn:
            result = conn.execute(
                "UPDATE mcp_configs SET enabled = ? WHERE id = ?",
                (1 if enabled else 0, id),
            ).rowcount
            return result
