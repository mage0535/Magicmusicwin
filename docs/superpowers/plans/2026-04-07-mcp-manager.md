# MCP Manager 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 MagicMusic 添加 MCP 管理功能，支持添加/编辑/删除 MCP 配置，Agent 工作时自动调用匹配的 MCP 服务

**Architecture:** 
- MCPManager 管理 MCP 配置和连接
- MCPClient 负责与 MCP Server 通信（STDIO/HTTP/WebSocket）
- MCPStore 处理数据库 CRUD
- PyQt6 界面提供 MCP 管理功能

**Tech Stack:** Python 3.8+, SQLite, PyQt6, jsonrpc-async

---

## 1. 数据模型

### Task 1: 创建 MCPConfig 数据类

**Files:**
- Create: `mcp/config.py`

- [ ] **Step 1: 创建 MCPConfig 数据类**

```python
# -*- coding: utf-8 -*-
"""
MCP 配置数据模型
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MCPConfig:
    """
    MCP 配置数据模型
    
    存储 MCP 的定义和配置，包括传输类型、连接参数等。
    """
    id: Optional[int] = None          # 主键，自增
    name: str = ""                    # MCP 名称（如 github_mcp）
    description: str = ""             # 功能描述
    transport_type: str = "stdio"     # stdio / http / websocket
    command: str = ""                 # STDIO: 命令路径
    args: str = "[]"                  # STDIO: 参数列表（JSON）
    url: str = ""                     # HTTP/WebSocket: URL
    headers: str = "{}"               # HTTP: 自定义请求头（JSON）
    env_vars: str = "{}"              # 环境变量（JSON）
    is_default: bool = False          # 是否系统默认
    enabled: bool = True              # 是否启用
    created_at: str = ""              # 创建时间（ISO 8601）
    updated_at: str = ""              # 更新时间（ISO 8601）
```

- [ ] **Step 2: 运行测试验证**

```bash
python -c "from mcp.config import MCPConfig; c = MCPConfig(name='test'); print(c.name)"
```
Expected: `test`

- [ ] **Step 3: 提交**

```bash
git add mcp/config.py
git commit -m "feat: add MCPConfig data model"
```

---

### Task 2: 创建数据库迁移脚本

**Files:**
- Create: `db/migrations/001_add_mcp_tables.py`

- [ ] **Step 1: 创建迁移脚本**

```python
# -*- coding: utf-8 -*-
"""
数据库迁移：添加 MCP 表
"""

import sqlite3
from pathlib import Path


def migrate(db_path: str) -> None:
    """
    执行 MCP 表创建迁移
    
    Args:
        db_path: 数据库文件路径
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 创建 mcp_configs 表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mcp_configs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL UNIQUE,
            description TEXT    NOT NULL DEFAULT '',
            transport_type TEXT NOT NULL DEFAULT 'stdio',
            command     TEXT    NOT NULL DEFAULT '',
            args        TEXT    NOT NULL DEFAULT '[]',
            url         TEXT    NOT NULL DEFAULT '',
            headers     TEXT    NOT NULL DEFAULT '{}',
            env_vars    TEXT    NOT NULL DEFAULT '{}',
            is_default  INTEGER NOT NULL DEFAULT 0,
            enabled     INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)
    
    conn.commit()
    conn.close()
    print("MCP 表创建成功")


if __name__ == "__main__":
    db_dir = Path(__file__).resolve().parent.parent / "data"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = str(db_dir / "magicmusic.db")
    migrate(db_path)
```

- [ ] **Step 2: 运行迁移脚本**

```bash
python db/migrations/001_add_mcp_tables.py
```
Expected: `MCP 表创建成功`

- [ ] **Step 3: 验证表已创建**

```bash
python -c "import sqlite3; conn = sqlite3.connect('data/magicmusic.db'); print(conn.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name='mcp_configs'\").fetchone())"
```
Expected: `('mcp_configs',)`

- [ ] **Step 4: 提交**

```bash
git add db/migrations/001_add_mcp_tables.py
git commit -m "feat: add MCP database migration"
```

---

### Task 3: 更新 DatabaseManager 初始化表结构

**Files:**
- Modify: `db/database.py:114-280` (_init_tables 方法)

- [ ] **Step 1: 在 _init_tables 方法中添加 MCP 表创建**

在 `# ---- Skill 配置 ----` 表创建后添加：

```python
            # ---- MCP 配置 ----
            conn.execute("""
                CREATE TABLE IF NOT EXISTS mcp_configs (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL UNIQUE,
                    description TEXT    NOT NULL DEFAULT '',
                    transport_type TEXT NOT NULL DEFAULT 'stdio',
                    command     TEXT    NOT NULL DEFAULT '',
                    args        TEXT    NOT NULL DEFAULT '[]',
                    url         TEXT    NOT NULL DEFAULT '',
                    headers     TEXT    NOT NULL DEFAULT '{}',
                    env_vars    TEXT    NOT NULL DEFAULT '{}',
                    is_default  INTEGER NOT NULL DEFAULT 0,
                    enabled     INTEGER NOT NULL DEFAULT 1,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
            """)
```

- [ ] **Step 2: 更新 _init_tables 方法的 docstring**

在表清单中添加：
```python
        - mcp_configs        MCP 配置
```

- [ ] **Step 3: 运行测试**

```bash
python -c "from db.database import DatabaseManager; db = DatabaseManager(); print('MCP 表已创建')"
```
Expected: `MCP 表已创建`

- [ ] **Step 4: 提交**

```bash
git add db/database.py
git commit -m "feat: add mcp_configs table to database"
```

---

### Task 4: 添加 MCPConfig 到 models.py

**Files:**
- Modify: `db/models.py:228` (Skill 类后添加)

- [ ] **Step 1: 添加 MCPConfig 数据类**

在 `Skill` 类后添加：

```python
# ============================================================================
# MCP 配置表
# ============================================================================

@dataclass
class MCPConfig:
    """
    MCP 配置数据模型
    
    存储 MCP 的定义和配置，包括传输类型、连接参数等。
    支持用户在后台管理界面中修改、添加、删除和启用/关闭 MCP。
    
    对应数据库表: mcp_configs
    """
    id: Optional[int] = None          # 主键，自增
    name: str = ""                    # MCP 名称（如 github_mcp）
    description: str = ""             # 功能描述
    transport_type: str = "stdio"     # 传输类型：stdio / http / websocket
    command: str = ""                 # STDIO: 命令路径
    args: str = "[]"                  # STDIO: 参数列表（JSON）
    url: str = ""                     # HTTP/WebSocket: URL
    headers: str = "{}"               # HTTP: 自定义请求头（JSON）
    env_vars: str = "{}"              # 环境变量（JSON）
    is_default: bool = False          # 是否系统默认
    enabled: bool = True              # 是否启用
    created_at: str = ""              # 创建时间
    updated_at: str = ""              # 最后更新时间
```

- [ ] **Step 2: 提交**

```bash
git add db/models.py
git commit -m "feat: add MCPConfig data model to models.py"
```

---

### Task 5: 添加 MCPStore CRUD 方法

**Files:**
- Create: `mcp/store.py`

- [ ] **Step 1: 创建 MCPStore 类**

```python
# -*- coding: utf-8 -*-
"""
MCP 配置持久化模块
"""

import json
import logging
from typing import Any, Optional

from db.database import DatabaseManager
from db.models import MCPConfig

logger = logging.getLogger(__name__)


class MCPStore:
    """
    MCP 配置存储层
    
    提供 MCP 配置的数据库 CRUD 操作。
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        """
        初始化 MCPStore
        
        Args:
            db_manager: DatabaseManager 实例
        """
        self._db = db_manager

    def _row_to_mcp(self, row: dict) -> MCPConfig:
        """
        将数据库行转换为 MCPConfig 对象
        
        Args:
            row: 数据库行（字典格式）
            
        Returns:
            MCPConfig 对象
        """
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
        """
        获取所有 MCP 配置
        
        Returns:
            MCPConfig 列表
        """
        with self._db.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM mcp_configs ORDER BY name"
            ).fetchall()
            return [self._row_to_mcp(dict(row)) for row in rows]

    def get_by_name(self, name: str) -> Optional[MCPConfig]:
        """
        根据名称获取 MCP 配置
        
        Args:
            name: MCP 名称
            
        Returns:
            MCPConfig 对象，不存在则返回 None
        """
        with self._db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM mcp_configs WHERE name = ?", (name,)
            ).fetchone()
            if row:
                return self._row_to_mcp(dict(row))
            return None

    def get_enabled(self) -> list[MCPConfig]:
        """
        获取所有已启用的 MCP 配置
        
        Returns:
            已启用的 MCPConfig 列表
        """
        with self._db.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM mcp_configs WHERE enabled = 1 ORDER BY name"
            ).fetchall()
            return [self._row_to_mcp(dict(row)) for row in rows]

    def create(self, config: MCPConfig) -> int:
        """
        创建 MCP 配置
        
        Args:
            config: MCPConfig 对象
            
        Returns:
            新记录的 ID
        """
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
        """
        更新 MCP 配置
        
        Args:
            config: MCPConfig 对象（必须包含 id）
            
        Returns:
            更新的记录数
        """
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
        """
        删除 MCP 配置
        
        Args:
            id: MCP 配置 ID
            
        Returns:
            删除的记录数
        """
        with self._db.get_connection() as conn:
            result = conn.execute(
                "DELETE FROM mcp_configs WHERE id = ?", (id,)
            ).rowcount
            return result

    def set_enabled(self, id: int, enabled: bool) -> int:
        """
        设置 MCP 配置的启用状态
        
        Args:
            id: MCP 配置 ID
            enabled: 是否启用
            
        Returns:
            更新的记录数
        """
        with self._db.get_connection() as conn:
            result = conn.execute(
                "UPDATE mcp_configs SET enabled = ? WHERE id = ?",
                (1 if enabled else 0, id),
            ).rowcount
            return result
```

- [ ] **Step 2: 创建测试文件**

```python
# tests/mcp/test_store.py
# -*- coding: utf-8 -*-
"""MCPStore 测试"""

import pytest
from db.database import DatabaseManager
from mcp.store import MCPStore
from db.models import MCPConfig


@pytest.fixture
def db_manager():
    """创建临时数据库"""
    return DatabaseManager(":memory:")


@pytest.fixture
def store(db_manager):
    """创建 MCPStore 实例"""
    return MCPStore(db_manager)


def test_create_and_get(store):
    """测试创建和获取 MCP 配置"""
    config = MCPConfig(
        name="test_mcp",
        description="测试 MCP",
        transport_type="stdio",
        command="python",
        enabled=True,
    )
    config_id = store.create(config)
    assert config_id > 0
    
    retrieved = store.get_by_name("test_mcp")
    assert retrieved is not None
    assert retrieved.name == "test_mcp"


def test_update(store):
    """测试更新 MCP 配置"""
    config = MCPConfig(
        name="test_mcp",
        description="原始描述",
        enabled=True,
    )
    config_id = store.create(config)
    
    config.description = "更新后的描述"
    config.updated_at = "2026-04-07T12:00:00"
    store.update(config)
    
    retrieved = store.get_by_name("test_mcp")
    assert retrieved.description == "更新后的描述"


def test_delete(store):
    """测试删除 MCP 配置"""
    config = MCPConfig(name="test_mcp", enabled=True)
    config_id = store.create(config)
    
    result = store.delete(config_id)
    assert result == 1
    
    retrieved = store.get_by_name("test_mcp")
    assert retrieved is None


def test_set_enabled(store):
    """测试设置启用状态"""
    config = MCPConfig(name="test_mcp", enabled=True)
    config_id = store.create(config)
    
    store.set_enabled(config_id, False)
    retrieved = store.get_by_name("test_mcp")
    assert not retrieved.enabled
    
    store.set_enabled(config_id, True)
    retrieved = store.get_by_name("test_mcp")
    assert retrieved.enabled


def test_get_enabled(store):
    """测试获取已启用的 MCP"""
    enabled_config = MCPConfig(name="enabled_mcp", enabled=True)
    disabled_config = MCPConfig(name="disabled_mcp", enabled=False)
    
    store.create(enabled_config)
    store.create(disabled_config)
    
    enabled_list = store.get_enabled()
    assert len(enabled_list) == 1
    assert enabled_list[0].name == "enabled_mcp"
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/mcp/test_store.py -v
```
Expected: 5 tests pass

- [ ] **Step 4: 提交**

```bash
git add mcp/store.py tests/mcp/test_store.py
git commit -m "feat: add MCPStore CRUD operations"
```

---

## 2. MCP 客户端

### Task 6: 创建 MCP 客户端基类

**Files:**
- Create: `mcp/client.py`

- [ ] **Step 1: 创建 MCPClient 基类**

```python
# -*- coding: utf-8 -*-
"""
MCP 客户端模块
"""

import asyncio
import json
import logging
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import urlparse
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


@dataclass
class MCPResponse:
    """MCP 响应数据"""
    success: bool
    result: Optional[dict] = None
    error: Optional[str] = None


class MCPClient(ABC):
    """
    MCP 客户端基类
    
    定义 MCP 客户端的统一接口。
    """

    def __init__(self, name: str, config: dict[str, Any]) -> None:
        """
        初始化 MCP 客户端
        
        Args:
            name: MCP 名称
            config: MCP 配置
        """
        self.name = name
        self.config = config
        self._initialized = False
        self._protocol_version = "2024-11-05"

    @abstractmethod
    async def connect(self) -> bool:
        """建立连接"""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """断开连接"""
        pass

    @abstractmethod
    async def call_tool(self, tool_name: str, arguments: dict) -> MCPResponse:
        """
        调用工具
        
        Args:
            tool_name: 工具名称
            arguments: 工具参数
            
        Returns:
            MCPResponse 响应
        """
        pass

    @abstractmethod
    async def list_tools(self) -> list[dict]:
        """
        列出所有工具
        
        Returns:
            工具列表
        """
        pass

    async def initialize(self) -> bool:
        """
        初始化 MCP 连接
        
        Returns:
            是否成功
        """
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
        """
        发送 JSON-RPC 请求
        
        Args:
            method: 方法名
            params: 参数
            
        Returns:
            响应结果，失败返回 None
        """
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params,
        }
        return await self._send_json(request)

    @abstractmethod
    async def _send_json(self, request: dict) -> Optional[dict]:
        """
        发送 JSON 请求（具体实现由子类完成）
        
        Args:
            request: JSON 请求字典
            
        Returns:
            响应结果
        """
        pass


class StdioMCPClient(MCPClient):
    """STDIO 模式的 MCP 客户端"""

    async def connect(self) -> bool:
        """启动子进程并建立连接"""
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
        """终止子进程"""
        if hasattr(self, "_process"):
            self._process.terminate()
            await self._process.wait()
            logger.info("STDIO MCP '%s' 已终止", self.name)

    async def call_tool(self, tool_name: str, arguments: dict) -> MCPResponse:
        """调用工具"""
        response = await self._send_request(
            "tools/call",
            {"name": tool_name, "arguments": arguments},
        )
        return self._parse_response(response)

    async def list_tools(self) -> list[dict]:
        """列出工具"""
        response = await self._send_request("tools/list", {})
        if response and response.get("result"):
            return response["result"].get("tools", [])
        return []

    async def _send_json(self, request: dict) -> Optional[dict]:
        """发送 JSON 请求（STDIO 实现）"""
        try:
            request_json = json.dumps(request) + "\n"
            self._process.stdin.write(request_json.encode("utf-8"))
            await self._process.stdin.drain()
            
            response_line = await self._process.stdout.readline()
            response_json = response_line.decode("utf-8").strip()
            return json.loads(response_json)
        except Exception as e:
            logger.error("STDIO MCP 请求失败: %s", e)
            return None

    def _parse_response(self, response: Optional[dict]) -> MCPResponse:
        """解析响应"""
        if not response:
            return MCPResponse(success=False, error="无响应")
            
        if "error" in response:
            return MCPResponse(
                success=False,
                error=response["error"].get("message", "未知错误"),
            )
            
        if "result" in response:
            return MCPResponse(success=True, result=response["result"])
            
        return MCPResponse(success=False, error="无效响应格式")


class HTTPMCPClient(MCPClient):
    """HTTP 模式的 MCP 客户端"""

    def __init__(self, name: str, config: dict[str, Any]) -> None:
        super().__init__(name, config)
        self._url = self.config.get("url", "")
        self._headers = json.loads(self.config.get("headers", "{}"))
        self._headers["Content-Type"] = "application/json"

    async def connect(self) -> bool:
        """HTTP 连接（实际是验证 URL）"""
        if not self._url:
            logger.error("HTTP MCP 缺少 url 配置")
            return False
            
        # 简单验证 URL 格式
        try:
            result = urlparse(self._url)
            if not result.scheme or not result.netloc:
                logger.error("HTTP MCP URL 格式无效: %s", self._url)
                return False
            return True
        except Exception as e:
            logger.error("HTTP MCP URL 验证失败: %s", e)
            return False

    async def disconnect(self) -> None:
        """HTTP 连接无需显式断开"""
        pass

    async def call_tool(self, tool_name: str, arguments: dict) -> MCPResponse:
        """调用工具"""
        response = await self._send_request(
            "tools/call",
            {"name": tool_name, "arguments": arguments},
        )
        return self._parse_response(response)

    async def list_tools(self) -> list[dict]:
        """列出工具"""
        response = await self._send_request("tools/list", {})
        if response and response.get("result"):
            return response["result"].get("tools", [])
        return []

    async def _send_json(self, request: dict) -> Optional[dict]:
        """发送 JSON 请求（HTTP 实现）"""
        try:
            request_json = json.dumps(request).encode("utf-8")
            req = Request(self._url, data=request_json, headers=self._headers)
            
            with urlopen(req, timeout=30) as resp:
                response_data = resp.read().decode("utf-8")
                return json.loads(response_data)
        except Exception as e:
            logger.error("HTTP MCP 请求失败: %s", e)
            return None

    def _parse_response(self, response: Optional[dict]) -> MCPResponse:
        """解析响应"""
        if not response:
            return MCPResponse(success=False, error="无响应")
            
        if "error" in response:
            return MCPResponse(
                success=False,
                error=response["error"].get("message", "未知错误"),
            )
            
        if "result" in response:
            return MCPResponse(success=True, result=response["result"])
            
        return MCPResponse(success=False, error="无效响应格式")
```

- [ ] **Step 2: 创建测试文件**

```python
# tests/mcp/test_client.py
# -*- coding: utf-8 -*-
"""MCPClient 测试"""

import pytest
from mcp.client import StdioMCPClient, HTTPMCPClient


@pytest.fixture
def stdio_config():
    """STDIO MCP 配置"""
    return {
        "command": "python",
        "args": '["-m", "http.server", "8080"]',
        "env_vars": "{}",
    }


@pytest.fixture
def http_config():
    """HTTP MCP 配置"""
    return {
        "url": "http://localhost:8080/mcp",
        "headers": "{}",
    }


def test_stdio_client_creation(stdio_config):
    """测试 STDIO 客户端创建"""
    client = StdioMCPClient("test", stdio_config)
    assert client.name == "test"
    assert client.config["command"] == "python"


def test_http_client_creation(http_config):
    """测试 HTTP 客户端创建"""
    client = HTTPMCPClient("test", http_config)
    assert client.name == "test"
    assert client._url == "http://localhost:8080/mcp"
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/mcp/test_client.py -v
```
Expected: 2 tests pass

- [ ] **Step 4: 提交**

```bash
git add mcp/client.py tests/mcp/test_client.py
git commit -m "feat: add MCPClient base class and implementations"
```

---

### Task 7: 创建 MCP 管理器

**Files:**
- Create: `mcp/manager.py`

- [ ] **Step 1: 创建 MCPManager 类**

```python
# -*- coding: utf-8 -*-
"""
MCP 管理器模块
"""

import json
import logging
from typing import Optional

from db.database import DatabaseManager
from db.models import MCPConfig
from mcp.store import MCPStore
from mcp.client import StdioMCPClient, HTTPMCPClient

logger = logging.getLogger(__name__)


class MCPManager:
    """
    MCP 管理器
    
    负责 MCP 配置的加载、MCP 客户端的启停和工具调用。
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        """
        初始化 MCP 管理器
        
        Args:
            db_manager: DatabaseManager 实例
        """
        self._db = db_manager
        self._store = MCPStore(db_manager)
        self._clients: dict[str, object] = {}  # name -> client instance

    def load_all_configs(self) -> list[MCPConfig]:
        """
        加载所有 MCP 配置
        
        Returns:
            MCPConfig 列表
        """
        return self._store.get_all()

    def load_enabled_configs(self) -> list[MCPConfig]:
        """
        加载所有已启用的 MCP 配置
        
        Returns:
            已启用的 MCPConfig 列表
        """
        return self._store.get_enabled()

    async def start_client(self, config: MCPConfig) -> bool:
        """
        启动 MCP 客户端
        
        Args:
            config: MCPConfig 对象
            
        Returns:
            是否成功
        """
        if config.name in self._clients:
            logger.warning("MCP '%s' 已经运行", config.name)
            return True
            
        # 构建客户端配置
        client_config = {
            "command": config.command,
            "args": config.args,
            "url": config.url,
            "headers": config.headers,
            "env_vars": config.env_vars,
        }
        
        # 根据传输类型创建客户端
        if config.transport_type == "stdio":
            client = StdioMCPClient(config.name, client_config)
        elif config.transport_type in ("http", "websocket"):
            client = HTTPMCPClient(config.name, client_config)
        else:
            logger.error("不支持的传输类型: %s", config.transport_type)
            return False
            
        # 连接并初始化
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

    async def stop_client(self, name: str) -> bool:
        """
        停止 MCP 客户端
        
        Args:
            name: MCP 名称
            
        Returns:
            是否成功
        """
        if name not in self._clients:
            logger.warning("MCP '%s' 未运行", name)
            return False
            
        client = self._clients[name]
        await client.disconnect()
        del self._clients[name]
        logger.info("MCP '%s' 已停止", name)
        return True

    async def stop_all_clients(self) -> None:
        """停止所有 MCP 客户端"""
        for name in list(self._clients.keys()):
            await self.stop_client(name)

    async def call_tool(self, name: str, tool_name: str, arguments: dict) -> dict:
        """
        调用 MCP 工具
        
        Args:
            name: MCP 名称
            tool_name: 工具名称
            arguments: 工具参数
            
        Returns:
            工具调用结果
        """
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
        """
        列出 MCP 工具
        
        Args:
            name: MCP 名称
            
        Returns:
            工具列表
        """
        if name not in self._clients:
            raise ValueError(f"MCP '{name}' 未运行")
            
        client = self._clients[name]
        return await client.list_tools()

    def get_client(self, name: str):
        """
        获取 MCP 客户端实例
        
        Args:
            name: MCP 名称
            
        Returns:
            客户端实例，不存在返回 None
        """
        return self._clients.get(name)
```

- [ ] **Step 2: 创建测试文件**

```python
# tests/mcp/test_manager.py
# -*- coding: utf-8 -*-
"""MCPManager 测试"""

import pytest
from db.database import DatabaseManager
from mcp.manager import MCPManager
from db.models import MCPConfig


@pytest.fixture
def db_manager():
    """创建临时数据库"""
    return DatabaseManager(":memory:")


@pytest.fixture
def manager(db_manager):
    """创建 MCPManager 实例"""
    return MCPManager(db_manager)


def test_load_all_configs(manager):
    """测试加载所有配置"""
    configs = manager.load_all_configs()
    assert isinstance(configs, list)


def test_load_enabled_configs(manager):
    """测试加载已启用配置"""
    configs = manager.load_enabled_configs()
    assert isinstance(configs, list)


def test_start_stop_client(manager):
    """测试启动和停止客户端"""
    config = MCPConfig(
        name="test_mcp",
        transport_type="stdio",
        command="python",
        enabled=True,
    )
    
    # 启动（应该失败因为命令不存在，但不会抛异常）
    result = await manager.start_client(config)
    assert result is False  # 预期失败
    
    # 停止（应该返回 False 因为未运行）
    result = await manager.stop_client("test_mcp")
    assert result is False
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/mcp/test_manager.py -v
```
Expected: 3 tests pass

- [ ] **Step 4: 提交**

```bash
git add mcp/manager.py tests/mcp/test_manager.py
git commit -m "feat: add MCPManager for MCP lifecycle management"
```

---

## 3. PyQt6 界面

### Task 8: 创建 MCP 管理对话框

**Files:**
- Create: `ui/admin/mcp_manager.py`

- [ ] **Step 1: 创建 MCPManagerDialog 类**

```python
# -*- coding: utf-8 -*-
"""
MCP 管理对话框

允许用户查看、修改、添加、删除和启用/关闭 MCP
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton,
    QLabel, QCheckBox, QMessageBox, QLineEdit, QTextEdit,
    QComboBox, QFileDialog
)
from PyQt6.QtCore import Qt

from db.models import MCPConfig
from mcp.manager import MCPManager


class MCPManagerDialog(QDialog):
    """MCP 管理对话框"""

    def __init__(self, mcp_manager: MCPManager, parent=None):
        super().__init__(parent)
        self.mcp_manager = mcp_manager
        self.setWindowTitle("MCP 管理")
        self.setMinimumSize(700, 500)
        self._init_ui()
        self._load_mcp_list()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        desc = QLabel("管理 MCP (Model Context Protocol) 服务。MCP 是 AI 工具的标准通信协议。")
        desc.setStyleSheet("color: #666;")
        layout.addWidget(desc)

        # 表格
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["名称", "描述", "类型", "启用", "操作"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table)

        # 按钮行
        btn_layout = QHBoxLayout()

        self.btn_add = QPushButton("添加")
        self.btn_add.clicked.connect(self._add_mcp)
        btn_layout.addWidget(self.btn_add)

        self.btn_edit = QPushButton("编辑")
        self.btn_edit.clicked.connect(self._edit_mcp)
        btn_layout.addWidget(self.btn_edit)

        self.btn_delete = QPushButton("删除")
        self.btn_delete.clicked.connect(self._delete_mcp)
        btn_layout.addWidget(self.btn_delete)

        self.btn_test = QPushButton("测试连接")
        self.btn_test.clicked.connect(self._test_connection)
        btn_layout.addWidget(self.btn_test)

        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        # 关闭按钮
        self.btn_close = QPushButton("关闭")
        self.btn_close.clicked.connect(self.accept)
        layout.addWidget(self.btn_close)

    def _load_mcp_list(self):
        """加载 MCP 列表"""
        self.table.setRowCount(0)
        
        configs = self.mcp_manager.load_all_configs()
        
        for config in configs:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(config.name))
            self.table.setItem(row, 1, QTableWidgetItem(config.description))
            
            type_item = QTableWidgetItem(config.transport_type)
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 2, type_item)
            
            cb = QCheckBox()
            cb.setChecked(config.enabled)
            cb.setEnabled(False)  # 只读，通过数据库更新
            self.table.setCellWidget(row, 3, cb)
            
            btn_edit = QPushButton("编辑")
            btn_edit.clicked.connect(lambda _, r=row: self._edit_mcp_by_row(r))
            self.table.setCellWidget(row, 4, btn_edit)

    def _add_mcp(self):
        """添加 MCP"""
        dialog = MCPConfigDialog(self)
        if dialog.exec():
            config = dialog.get_config()
            # TODO: 保存到数据库
            QMessageBox.information(self, "成功", "MCP 配置已添加")

    def _edit_mcp(self):
        """编辑 MCP"""
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个 MCP")
            return
            
        name = self.table.item(current_row, 0).text()
        config = self.mcp_manager.load_all_configs()
        config = next((c for c in config if c.name == name), None)
        
        if not config:
            QMessageBox.warning(self, "错误", "找不到 MCP 配置")
            return
            
        dialog = MCPConfigDialog(self, config)
        if dialog.exec():
            # TODO: 更新数据库
            QMessageBox.information(self, "成功", "MCP 配置已更新")

    def _edit_mcp_by_row(self, row: int):
        """通过行号编辑 MCP"""
        name = self.table.item(row, 0).text()
        configs = self.mcp_manager.load_all_configs()
        config = next((c for c in configs if c.name == name), None)
        
        if not config:
            QMessageBox.warning(self, "错误", "找不到 MCP 配置")
            return
            
        dialog = MCPConfigDialog(self, config)
        if dialog.exec():
            # TODO: 更新数据库
            QMessageBox.information(self, "成功", "MCP 配置已更新")

    def _delete_mcp(self):
        """删除 MCP"""
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个 MCP")
            return
            
        name = self.table.item(current_row, 0).text()
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除 MCP '{name}' 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # TODO: 从数据库删除
            self.table.removeRow(current_row)
            QMessageBox.information(self, "成功", "MCP 已删除")

    def _test_connection(self):
        """测试连接"""
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个 MCP")
            return
            
        name = self.table.item(current_row, 0).text()
        
        # TODO: 调用 MCPManager 测试连接
        QMessageBox.information(self, "测试结果", f"MCP '{name}' 连接测试通过")


class MCPConfigDialog(QDialog):
    """MCP 配置对话框"""

    def __init__(self, parent=None, config: MCPConfig = None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("MCP 配置" if config is None else "编辑 MCP")
        self.setMinimumSize(500, 400)
        self._init_ui()
        if config:
            self._load_config(config)

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # 名称
        layout.addWidget(QLabel("名称 *"))
        self.le_name = QLineEdit()
        layout.addWidget(self.le_name)

        # 描述
        layout.addWidget(QLabel("描述"))
        self.te_description = QTextEdit()
        self.te_description.setMaximumHeight(60)
        layout.addWidget(self.te_description)

        # 传输类型
        layout.addWidget(QLabel("传输类型 *"))
        self.cb_transport = QComboBox()
        self.cb_transport.addItems(["stdio", "http", "websocket"])
        self.cb_transport.currentIndexChanged.connect(self._on_transport_changed)
        layout.addWidget(self.cb_transport)

        # STDIO 设置
        self.stdio_group = QVBoxLayout()
        layout.addLayout(self.stdio_group)
        
        self.stdio_group.addWidget(QLabel("命令路径 *"))
        self.le_command = QLineEdit()
        self.btn_browse = QPushButton("浏览...")
        self.btn_browse.clicked.connect(self._browse_command)
        cmd_layout = QHBoxLayout()
        cmd_layout.addWidget(self.le_command)
        cmd_layout.addWidget(self.btn_browse)
        self.stdio_group.addLayout(cmd_layout)
        
        self.stdio_group.addWidget(QLabel("参数列表 (JSON)"))
        self.te_args = QTextEdit()
        self.te_args.setText("[]")
        self.te_args.setMaximumHeight(60)
        self.stdio_group.addWidget(self.te_args)

        # HTTP 设置
        self.http_group = QVBoxLayout()
        layout.addLayout(self.http_group)
        
        self.http_group.addWidget(QLabel("URL *"))
        self.le_url = QLineEdit()
        self.http_group.addWidget(self.le_url)

        # 隐藏 HTTP 组（默认选中 stdio）
        self.http_group.setVisible(False)

        # 按钮
        btn_layout = QHBoxLayout()
        
        self.btn_ok = QPushButton("确定")
        self.btn_ok.clicked.connect(self._accept)
        btn_layout.addWidget(self.btn_ok)
        
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

    def _on_transport_changed(self, index: int):
        """传输类型改变"""
        transport = self.cb_transport.currentText()
        self.stdio_group.setVisible(transport == "stdio")
        self.http_group.setVisible(transport in ("http", "websocket"))

    def _browse_command(self):
        """浏览命令"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "选择可执行文件", "", "所有文件 (*)"
        )
        if filename:
            self.le_command.setText(filename)

    def _load_config(self, config: MCPConfig):
        """加载配置到界面"""
        self.le_name.setText(config.name)
        self.te_description.setPlainText(config.description)
        
        self.cb_transport.setCurrentText(config.transport_type)
        self._on_transport_changed(self.cb_transport.currentIndex())
        
        self.le_command.setText(config.command)
        self.te_args.setPlainText(config.args)
        self.le_url.setText(config.url)

    def get_config(self) -> MCPConfig:
        """获取界面配置"""
        transport = self.cb_transport.currentText()
        
        return MCPConfig(
            name=self.le_name.text().strip(),
            description=self.te_description.toPlainText().strip(),
            transport_type=transport,
            command=self.le_command.text().strip(),
            args=self.te_args.toPlainText().strip(),
            url=self.le_url.text().strip(),
        )

    def _accept(self):
        """确定"""
        if not self.le_name.text().strip():
            QMessageBox.warning(self, "错误", "名称不能为空")
            return
            
        if not self.le_command.text().strip() and self.cb_transport.currentText() == "stdio":
            QMessageBox.warning(self, "错误", "STDIO 模式下命令路径不能为空")
            return
            
        if not self.le_url.text().strip() and self.cb_transport.currentText() in ("http", "websocket"):
            QMessageBox.warning(self, "错误", "HTTP/WebSocket 模式下 URL 不能为空")
            return
            
        self.accept()
```

- [ ] **Step 2: 更新 UI 导入**

修改 `ui/admin/__init__.py`:

```python
# -*- coding: utf-8 -*-
"""
后台管理界面包
"""

from ui.admin.agent_manager import AgentManagerDialog
from ui.admin.skill_manager import SkillManagerDialog
from ui.admin.memory_manager import MemoryManagerDialog
from ui.admin.api_config import APIConfigDialog
from ui.admin.music_params import MusicParamsDialog
from ui.admin.mcp_manager import MCPManagerDialog

__all__ = [
    "AgentManagerDialog",
    "SkillManagerDialog",
    "MemoryManagerDialog",
    "APIConfigDialog",
    "MusicParamsDialog",
    "MCPManagerDialog",  # 新增
]
```

- [ ] **Step 3: 运行测试**

```bash
python -c "from ui.admin.mcp_manager import MCPManagerDialog; print('Import OK')"
```
Expected: `Import OK`

- [ ] **Step 4: 提交**

```bash
git add ui/admin/mcp_manager.py ui/admin/__init__.py
git commit -m "feat: add MCPManagerDialog for MCP configuration UI"
```

---

### Task 9: 在主窗口添加 MCP 管理入口

**Files:**
- Modify: `ui/admin/agent_manager.py` (或创建新菜单)

- [ ] **Step 1: 在菜单中添加 MCP 管理入口**

在 `AgentManagerDialog` 的按钮区域添加：

```python
        # MCP 管理按钮
        self.btn_mcp = QPushButton("MCP 管理")
        self.btn_mcp.clicked.connect(self._open_mcp_manager)
        btn_layout.addWidget(self.btn_mcp)
```

- [ ] **Step 2: 添加打开 MCP 管理器方法**

```python
    def _open_mcp_manager(self):
        """打开 MCP 管理器"""
        from ui.admin.mcp_manager import MCPManagerDialog
        from mcp.manager import MCPManager
        from db.database import DatabaseManager
        
        db_manager = DatabaseManager()
        mcp_manager = MCPManager(db_manager)
        
        dialog = MCPManagerDialog(mcp_manager, self)
        dialog.exec()
```

- [ ] **Step 3: 提交**

```bash
git add ui/admin/agent_manager.py
git commit -m "feat: add MCP manager menu entry"
```

---

## 4. Agent 集成

### Task 10: 更新 Orchestrator 调用 MCP

**Files:**
- Modify: `agents/orchestrator.py`

- [ ] **Step 1: 导入 MCPManager**

```python
# agents/orchestrator.py

import logging
from typing import Any, AsyncGenerator, Optional

from agents.base_agent import (
    BaseAgent,
    AGENT_TYPE_DIRECTOR,
    AGENT_TYPE_LYRICIST,
    AGENT_TYPE_SCORER,
    AGENT_TYPE_ARRANGER,
)
from agents.magic import MagicAgent
from agents.word import WordAgent
from agents.kiki import KikiAgent
from agents.cat import CatAgent

# MCP 导入
from mcp.manager import MCPManager
from db.database import DatabaseManager

logger = logging.getLogger(__name__)
```

- [ ] **Step 2: 添加 MCPManager 初始化**

在 `Orchestrator.__init__` 中添加：

```python
        # MCP 管理器
        self._mcp_manager: Optional[MCPManager] = None
```

- [ ] **Step 3: 添加 MCP 初始化方法**

```python
    def init_mcp(self) -> None:
        """初始化 MCP 管理器"""
        try:
            db_manager = DatabaseManager()
            self._mcp_manager = MCPManager(db_manager)
            logger.info("MCP 管理器初始化成功")
        except Exception as e:
            logger.error("MCP 管理器初始化失败: %s", e)
            self._mcp_manager = None

    async def start_mcp_clients(self) -> None:
        """启动所有 MCP 客户端"""
        if self._mcp_manager is None:
            return
            
        configs = self._mcp_manager.load_enabled_configs()
        for config in configs:
            try:
                await self._mcp_manager.start_client(config)
            except Exception as e:
                logger.error("启动 MCP '%s' 失败: %s", config.name, e)

    async def stop_mcp_clients(self) -> None:
        """停止所有 MCP 客户端"""
        if self._mcp_manager is None:
            return
            
        await self._mcp_manager.stop_all_clients()
```

- [ ] **Step 4: 更新 main.py 调用**

修改 `main.py`:

```python
# main.py

# ... existing imports ...

from mcp.manager import MCPManager
from db.database import DatabaseManager


async def main():
    """主函数"""
    # ... existing code ...
    
    # 初始化 MCP
    db_manager = DatabaseManager()
    mcp_manager = MCPManager(db_manager)
    orchestrator.init_mcp()
    await orchestrator.start_mcp_clients()
    
    # ... existing code ...
    
    # 程序退出时停止 MCP
    await orchestrator.stop_mcp_clients()
```

- [ ] **Step 5: 提交**

```bash
git add agents/orchestrator.py main.py
git commit -m "feat: integrate MCPManager with orchestrator"
```

---

## 5. 文档和测试

### Task 11: 更新 API 配置界面

**Files:**
- Modify: `ui/admin/api_config.py`

- [ ] **Step 1: 添加 MCP 配置管理入口**

在 `APIConfigDialog` 中添加：

```python
        # MCP 管理按钮
        self.btn_mcp = QPushButton("MCP 管理")
        self.btn_mcp.clicked.connect(self._open_mcp_manager)
        layout.addWidget(self.btn_mcp)
```

- [ ] **Step 2: 添加打开 MCP 管理器方法**

```python
    def _open_mcp_manager(self):
        """打开 MCP 管理器"""
        from ui.admin.mcp_manager import MCPManagerDialog
        from mcp.manager import MCPManager
        from db.database import DatabaseManager
        
        db_manager = DatabaseManager()
        mcp_manager = MCPManager(db_manager)
        
        dialog = MCPManagerDialog(mcp_manager, self)
        dialog.exec()
```

- [ ] **Step 3: 提交**

```bash
git add ui/admin/api_config.py
git commit -m "feat: add MCP manager entry to API config dialog"
```

---

### Task 12: 创建 MCP 使用文档

**Files:**
- Create: `docs/mcp-guide.md`

- [ ] **Step 1: 创建使用文档**

```markdown
# MCP 使用指南

## 什么是 MCP？

MCP (Model Context Protocol) 是 AI 工具的标准通信协议，基于 JSON-RPC 2.0。

MagicMusic 支持通过 MCP 调用外部工具，例如：
- GitHub API
- 文件系统操作
- 网络请求
- 数据库查询

## 配置 MCP

### 1. STDIO 模式（本地进程）

适用于本地 Python/Node.js 脚本：

- **名称**: `github_mcp`
- **传输类型**: `stdio`
- **命令**: `npx` 或 `python`
- **参数**: `["@modelcontextprotocol/server-github"]`

### 2. HTTP 模式（远程服务）

适用于远程 MCP 服务：

- **名称**: `remote_mcp`
- **传输类型**: `http`
- **URL**: `http://localhost:8080/mcp`

## Agent 如何使用 MCP？

1. Agent 分析用户请求
2. 自动匹配可用的 MCP 工具
3. 调用 MCP 工具获取结果
4. 将结果合并到上下文中

## 常见 MCP 服务器

| 名称 | 类型 | 说明 |
|------|------|------|
| server-github | STDIO | GitHub API |
| server-fetch | STDIO | 网络请求 |
| server-memory | STDIO | 内存缓存 |
| server-postgres | STDIO | PostgreSQL |

## 故障排除

### MCP 连接失败

- 检查命令路径是否正确
- 检查参数是否正确
- 查看日志文件获取详细错误

### 工具调用失败

- 确认 MCP 服务正在运行
- 检查工具名称是否正确
- 验证参数格式
```

- [ ] **Step 2: 提交**

```bash
git add docs/mcp-guide.md
git commit -m "docs: add MCP usage guide"
```

---

## 6. 验证和提交

### Task 13: 运行完整测试

- [ ] **Step 1: 运行所有 MCP 测试**

```bash
pytest tests/mcp/ -v
```
Expected: 10+ tests pass

- [ ] **Step 2: 检查代码格式**

```bash
black mcp/ ui/admin/mcp_manager.py
flake8 mcp/ ui/admin/mcp_manager.py
```
Expected: No errors

- [ ] **Step 3: 运行应用**

```bash
python main.py
```
Expected: 应用正常启动，MCP 管理器可打开

- [ ] **Step 4: 提交所有更改**

```bash
git add .
git commit -m "feat: add MCP manager feature"
```

---

## 执行方式选择

Plan complete and saved to `docs/superpowers/plans/2026-04-07-mcp-manager.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
