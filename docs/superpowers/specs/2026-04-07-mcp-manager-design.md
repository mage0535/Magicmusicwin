# MCP 管理器设计方案

> 创建日期: 2026-04-07
> 项目: MagicMusic Win

---

## 1. 概述

### 1.1 目标

为 MagicMusic 桌面应用增加 MCP (Model Context Protocol) 管理功能，允许用户添加、修改、删除 MCP 配置。Agent 工作时，总监 (Magic) 先读取 MCP 配置，如有匹配则调用 MCP 服务。

### 1.2 背景

- MagicMusic 已有 Agent 系统（Magic/Word/Kiki/Cat）和 Skill 系统
- MCP 是标准化的 AI 工具协议，基于 JSON-RPC 2.0
- 需要支持两种传输方式：STDIO（本地进程）和 HTTP/WebSocket（远程服务）

---

## 2. 架构设计

### 2.1 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    MagicMusic App                       │
├─────────────────────────────────────────────────────────┤
│  UI层                    │  业务层              │ 数据层 │
│  ┌──────────────┐        │  ┌──────────────┐    │ ┌─────────┐
│  │ MCP管理界面   │◄──────►│  │ MCPManager   │◄──►│ │ mcp_configs
│  │ mcp_manager  │        │  │ (MCP管理器)   │    │ │ 表      │
│  └──────────────┘        │  └──────────────┘    │ └─────────┘
│         │                │         │              │
│         ▼                │         ▼              │
│  ┌──────────────┐        │  ┌──────────────┐     │
│  │ Skill管理界面 │        │  │ Orchestrator │     │
│  └──────────────┘        │  │ (总监)       │     │
│                          │  └──────────────┘     │
│                          │         │              │
│                          │         ▼              │
│                          │  ┌──────────────┐     │
│                          │  │ MCPClient    │     │
│                          │  │ (MCP客户端)  │     │
│                          │  └──────────────┘     │
└──────────────────────────┴────────────────────────┘
```

### 2.2 组件职责

| 组件 | 职责 |
|------|------|
| `MCPManager` | MCP 配置的注册、加载、启停管理 |
| `MCPClient` | 与 MCP Server 通信（支持 STDIO/HTTP/WebSocket） |
| `MCPConfig` | MCP 配置数据模型 |
| `MCPDialog` | PyQt6 管理界面 |
| `MCPStore` | MCP 配置持久化（数据库 CRUD） |

---

## 3. 数据模型

### 3.1 数据库表: mcp_configs

参考现有的 `skills` 表设计：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| name | TEXT | MCP 名称（唯一标识） |
| description | TEXT | 功能描述 |
| transport_type | TEXT | 传输类型：stdio / http / websocket |
| command | TEXT | STDIO 模式：可执行命令路径 |
| args | TEXT | STDIO 模式：参数列表（JSON 数组） |
| url | TEXT | HTTP/WebSocket 模式：服务 URL |
| headers | TEXT | HTTP 模式：自定义请求头（JSON 对象） |
| env_vars | TEXT | 环境变量（JSON 对象） |
| is_default | INTEGER | 是否系统默认（0/1） |
| enabled | INTEGER | 是否启用（0/1） |
| created_at | TEXT | 创建时间（ISO 8601） |
| updated_at | TEXT | 更新时间（ISO 8601） |

### 3.2 Python 数据类

```python
@dataclass
class MCPConfig:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    transport_type: str = "stdio"  # stdio / http / websocket
    command: str = ""
    args: str = "[]"
    url: str = ""
    headers: str = "{}"
    env_vars: str = "{}"
    is_default: bool = False
    enabled: bool = True
    created_at: str = ""
    updated_at: str = ""
```

---

## 4. MCP 协议实现

### 4.1 支持的传输类型

| 类型 | 说明 | 适用场景 |
|------|------|----------|
| stdio | 标准输入输出 | 本地 Python/Node.js 脚本 |
| http | HTTP POST | 远程 MCP 服务 |
| websocket | WebSocket | 需要双向通信的场景 |

### 4.2 JSON-RPC 2.0 消息格式

```python
# 请求消息
{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "tool_name",
        "arguments": {...}
    }
}

# 响应消息
{
    "jsonrpc": "2.0",
    "id": 1,
    "result": {
        "content": [
            {"type": "text", "text": "结果文本"}
        ]
    }
}
```

### 4.3 核心方法

| 方法 | 说明 |
|------|------|
| `initialize` | 初始化握手，协商协议版本和能力 |
| `tools/list` | 列出可用工具 |
| `tools/call` | 调用指定工具 |
| `resources/list` | 列出可用资源（可选） |
| `prompts/list` | 列出可用提示词模板（可选） |

---

## 5. Agent 集成流程

### 5.1 总监 (Magic) 工作流程修改

```
用户请求
    │
    ▼
┌─────────────────────────┐
│ Magic (总监)            │
│ 1. 分析用户需求          │
│ 2. 读取 MCP 配置        │◄── 新增步骤
│ 3. 匹配可用 MCP 工具    │◄── 新增步骤
└───────────┬─────────────┘
            │
            ▼
    ┌───────────────────┐
    │ 有匹配 MCP 工具   │──── 建立 MCP 连接
    └───────────┬───────┘              │
                ▼                       ▼
        无匹配 MCP               调用 MCP 工具
                │                       │
                ▼                       ▼
        原有流程继续            合并结果到上下文
```

### 5.2 MCP 匹配逻辑

1. Agent 分析用户请求，提取需要的工具类型
2. 查询已启用的 MCP 配置
3. 调用 `tools/list` 获取各 MCP 的可用工具
4. 匹配需求与可用工具，选择最佳 MCP
5. 调用 `tools/call` 执行工具

---

## 6. 用户界面

### 6.1 MCP 管理对话框

参考现有的 `SkillManagerDialog` 设计：

- 表格展示所有 MCP 配置
- 列：名称、描述、传输类型、启用状态
- 按钮：添加、编辑、删除、启用/禁用、测试连接

### 6.2 添加/编辑对话框

字段：
- 名称（必填）
- 描述（可选）
- 传输类型（下拉：stdio / http / websocket）
- 命令路径（STDIO 模式）
- 参数列表（STDIO 模式）
- URL（HTTP/WebSocket 模式）
- 请求头（HTTP 模式，可选）
- 环境变量（可选）

---

## 7. 文件结构

```
mcp/
├── __init__.py
├── config.py              # MCPConfig 数据类
├── store.py               # MCP 配置持久化（数据库 CRUD）
├── manager.py             # MCP 管理器（加载、启停）
├── client.py              # MCP 客户端（协议实现）
└── protocol.py            # JSON-RPC 协议工具

ui/
└── admin/
    └── mcp_manager.py     # PyQt6 管理界面
```

---

## 8. 错误处理

| 错误类型 | 处理方式 |
|----------|----------|
| 连接失败 | 重试 3 次，记录日志，继续原有流程 |
| 工具不存在 | 记录警告，返回空结果 |
| 调用超时 | 30 秒超时，返回超时错误 |
| 协议错误 | 记录错误详情，返回错误信息 |

---

## 9. 安全考虑

- STDIO 模式：验证命令路径是否在允许列表
- HTTP 模式：支持自定义请求头（API Key、Bearer Token）
- 敏感信息：环境变量加密存储
- 沙箱：STDIO 进程超时自动终止

---

## 10. 实施计划

详见后续 Implementation Plan 文档。

---

## 11. 验收标准

- [ ] 用户可以在界面添加、编辑、删除 MCP 配置
- [ ] 支持 STDIO 和 HTTP 两种传输方式
- [ ] Agent 工作时自动检查并调用匹配的 MCP
- [ ] MCP 调用结果正确合并到 Agent 上下文
- [ ] 错误处理完善，不影响原有流程
