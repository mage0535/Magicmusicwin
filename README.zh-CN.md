# 🎵 MagicMusic — AI-Powered Music Creation Platform

[](#-magicmusic--ai-powered-music-creation-platform)

> **输入音乐创作需求，让 4 个 AI Agent 自动完成作词、作曲、编曲全流程。**
> 
> 支持流行、摇滚、民谣、电子等多种音乐风格 — **风格无关**。

[English](README.md) | [中文](README.zh-CN.md)

---

## 📋 概览

[](#-概览)

| 模块 | 功能 | 输出 |
|------|------|------|
| 🎤 **Magic (总监)** | 任务分配、协调 Agent 协作、质量控制 | 创作计划 + 进度跟踪 |
| 📝 **Word (作词)** | 歌词创作、韵脚优化、情感表达 | 完整歌词 + 结构分析 |
| 🎼 **Kiki (作曲)** | 旋律创作、和弦编排、节奏设计 | 简谱 + 和弦谱 |
| 🎹 **Cat (编曲)** | 编曲制作、音色选择、混音建议 | 编曲方案 + MIDI 文件 |

---

### 📸 界面截图

[](#-界面截图)

![MagicMusic 主界面 - 创作输入表单](/1.png)
*图 1: 音乐创作输入表单*

![Agent 协作状态 - 实时进度显示](/3.png)
*图 2: Agent 配置

![歌词创作结果 - 情感分析](/2.png)
*图 3: 歌词创作结果和情感分析*

![简谱生成 - 和弦编排](/4.png)
*图 4: 简谱生成和和弦编排*

---

### 🏗️ 系统架构

[](#️-系统架构)

```
┌─────────────────────────────────────────────────────────────────┐
│                          Frontend                               │
│               Python + PyQt6 + Qt Widgets                       │
│                                                                 │
│  ┌──────────┐  ┌────────────┐  ┌──────────┐  ┌──────────────┐  │
│  │Main Window│ │AgentStatus │ │ ScoreView│ │SettingsDialog│  │
│  └────┬─────┘  └────────────┘  └──────────┘  └──────────────┘  │
│       │  Agent Orchestration                                    │
├───────┼─────────────────────────────────────────────────────────┤
│       │                                                          │
├───────┼─────────────────────────────────────────────────────────┤
│       ▼                     Backend                              │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                  Orchestrator (调度器)                   │    │
│  │                                                         │    │
│  │  ┌──────────────────────────────────────────────────┐   │    │
│  │  │                                                  │   │    │
│  │  │  ┌─────────┐  ┌─────────┐  ┌─────────┐          │   │    │
│  │  │  │ Magic   │  │  Word   │  │  Kiki   │          │   │    │
│  │  │  │(总监)   │  │ (作词)  │  │ (作曲)  │          │   │    │
│  │  │  └────┬────┘  └────┬────┘  └────┬────┘          │   │    │
│  │  │       │            │            │                │   │    │
│  │  │       └────────────┴────────────┘                │   │    │
│  │  │                    │                             │   │    │
│  │  │                    ▼                             │   │    │
│  │  │          ┌────────────────┐                      │   │    │
│  │  │          │     Cat        │ (depends on all)    │   │    │
│  │  │          │    (编曲)      │                      │   │    │
│  │  │          └────────────────┘                      │   │    │
│  │  └──────────────────────────────────────────────────┘   │    │
│  │                                                         │    │
│  │  ┌──────────────── AI Router ───────────────────────┐   │    │
│  │  │ OpenAI │ Anthropic │ DeepSeek │ Custom LLM      │   │    │
│  │  └─────────────────────────────────────────────────┘   │    │
│  │                                                         │    │
│  │  ┌──────────────── Services ────────────────────────┐   │    │
│  │  │ MCP Manager │ Skill Registry │ Database          │   │    │
│  │  └─────────────────────────────────────────────────┘   │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

---

### 📂 项目结构

[](#-项目结构)

```
MagicMusic/
├── data/                            # 数据库文件（运行时创建）
│   └── magicmusic.db
├── dist/                            # 打包输出
│   └── MagicMusic.exe
├── docs/
│   ├── mcp-guide.md                # MCP 使用指南
│   └── api-setup.md                # API 配置指南
├── static/
│   └── Screenshot/
│       ├── main_interface.png
│       ├── agent_status.png
│       ├── lyrics_result.png
│       └── score_result.png
├── agents/
│   ├── __init__.py
│   ├── base_agent.py               # Agent 基类
│   ├── orchestrator.py             # 调度器
│   ├── magic.py                    # 总监 Agent
│   ├── word.py                     # 作词 Agent
│   ├── kiki.py                     # 作曲 Agent
│   └── cat.py                      # 编曲 Agent
├── ai/
│   ├── __init__.py
│   ├── ai_router.py                # AI 路由
│   ├── llm_client.py               # LLM 客户端
│   └── providers/
│       ├── openai_provider.py
│       ├── anthropic_provider.py
│       └── deepseek_provider.py
├── core/
│   ├── __init__.py
│   └── music_theory.py             # 音乐理论工具
├── db/
│   ├── __init__.py
│   ├── database.py                 # 数据库管理
│   └── models.py                   # 数据模型
├── memory/
│   ├── __init__.py
│   └── memory_manager.py           # 记忆管理
├── skills/
│   ├── __init__.py
│   ├── skill_registry.py           # 技能注册
│   ├── search_web.py               # 网络搜索
│   ├── read_url.py                 # URL 读取
│   └── compare_sources.py          # 源比较
├── mcp/
│   ├── __init__.py
│   ├── config.py                   # MCP 配置
│   ├── client.py                   # MCP 客户端
│   ├── manager.py                  # MCP 管理器
│   └── store.py                    # MCP 存储
├── ui/
│   ├── __init__.py
│   ├── main_window.py              # 主窗口
│   └── admin/
│       ├── api_config.py           # API 配置
│       ├── agent_manager.py        # Agent 管理
│       ├── skill_manager.py        # Skill 管理
│       ├── mcp_manager.py          # MCP 管理
│       └── memory_manager.py       # 记忆管理
├── .gitignore
├── main.py                         # 程序入口
├── README.md                       # 本文档
├── RELEASE_NOTES_v1.0.0.md         # 发布说明
└── requirements.txt                # Python 依赖
```

---

### 🛠️ 技术栈

[](#️-技术栈)

| 层级 | 技术 | 版本 |
|------|------|------|
| **前端** | Python + PyQt6 | 3.14+ / 6.x |
| **后端** | Python + SQLite | 3.14+ / 3.x |
| **AI 集成** | OpenAI 兼容接口 | Multiple |
| **打包** | PyInstaller | 6.19.0 |
| **数据库** | SQLite3 | 内置 |

---

### 🚀 快速开始

[](#-快速开始)

#### 下载运行

[](#下载运行)

```bash
# 1. 下载可执行文件
# 访问 https://github.com/YOUR_USERNAME/MagicMusic/releases/latest
# 下载 MagicMusic.exe

# 2. 双击运行
MagicMusic.exe

# 3. 配置 AI 服务
# 设置 → AI 服务配置 → 添加服务商信息
```

#### 源码运行

[](#源码运行)

```bash
# 1. 克隆仓库
git clone https://github.com/YOUR_USERNAME/MagicMusic.git
cd MagicMusic

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行程序
python main.py
```

**主界面：** `http://localhost:8000` (桌面应用，无端口)

---

### 📡 API 配置示例

[](#-api-配置示例)

**配置步骤：**

1. 点击菜单 **设置** → **AI 服务配置**
2. 点击 **"添加服务商"**
3. 填写信息：

```
服务商名称：Kimi-K2.5
用途类型：LLM - 文字生成
API URL: https://api.moonshot.cn/v1
模型：kimi-k2.5
API Key: sk-xxxxxxxxxxxxxxxx
```

4. 点击 **"测试"** 验证配置
5. 配置自动保存

**支持的 AI 服务商：**

- ✅ Kimi (月之暗面)
- ✅ DeepSeek (深度求索)
- ✅ 通义千问 (阿里云)
- ✅ 文心一言 (百度)
- ✅ 任何 OpenAI 兼容接口

---

### 🎵 创作流程

[](#-创作流程)

**1. 输入需求**

```
创作一首关于"春天"的流行歌曲
目标用户：年轻人
情感基调：温暖、希望
节奏：中速
```

**2. Agent 协作**

```
Magic (总监) → 分析需求，分配任务
    ↓
Word (作词) → 创作歌词（主歌 + 副歌）
    ↓
Kiki (作曲) → 创作旋律（简谱 + 和弦）
    ↓
Cat (编曲) → 编曲制作（MIDI + 音色）
```

**3. 输出结果**

```
✅ 完整歌词（含结构分析）
✅ 简谱（含和弦标记）
✅ MIDI 文件
✅ 编曲方案
```

---

### 📊 数据模型

[](#-数据模型)

**AI 服务配置表 (api_providers)**

```sql
CREATE TABLE api_providers (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    provider_type   TEXT NOT NULL DEFAULT 'llm',
    config          TEXT NOT NULL DEFAULT '{}',
    enabled         INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
```

**MCP 配置表 (mcp_configs)**

```sql
CREATE TABLE mcp_configs (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    transport_type  TEXT NOT NULL DEFAULT 'stdio',
    command         TEXT,
    url             TEXT,
    enabled         INTEGER NOT NULL DEFAULT 1
);
```

---

### 🔌 MCP 插件系统

[](#-mcp-插件系统)

| 插件类型 | 状态 | 说明 |
|---------|------|------|
| `stdio` | ✅ | 本地进程通信 |
| `http` | ✅ | HTTP API 调用 |
| `websocket` | ✅ | WebSocket 双向通信 |

**配置示例：**

```json
{
  "name": "github_mcp",
  "transport_type": "stdio",
  "command": "npx",
  "args": ["@modelcontextprotocol/server-github"]
}
```

---

### 📈 版本路线图

[](#-版本路线图)

| 版本 | 状态 | 重点 |
|------|------|------|
| v0.0.1 | ✅ | 项目骨架 + 基础 Agent |
| v0.1.0 | ✅ | MCP 管理器 + UI 界面 |
| v1.0.0 | ✅ | 完整功能 + 配置持久化 |
| v1.1.0 | 🔜 | 更多音乐风格支持 |
| v1.5.0 | 📋 | MIDI 导出 + 音频生成 |
| v2.0.0 | 📋 | 历史项目库 + 行业基准 |

---

### 📄 许可证

[](#-许可证)

Copyright © 2026 Magic&Kiki. All rights reserved.

---

## 🎯 核心功能

### AI Agent 系统

- **Magic (总监)**: 任务分配、进度跟踪、质量控制
- **Word (作词)**: 歌词创作、韵脚优化、情感分析
- **Kiki (作曲)**: 旋律生成、和弦编排、节奏设计
- **Cat (编曲)**: 编曲制作、音色选择、MIDI 生成

### MCP 管理器

- 完整的外部工具集成支持
- 支持 STDIO/HTTP/WebSocket 传输
- 图形化配置界面
- 即时保存和加载

### 技能系统

- 可插拔的技能架构
- 网络搜索、URL 读取、源比较
- 技能注册和管理
- 动态加载和卸载

### 数据持久化

- 本地 SQLite 数据库
- AI 服务配置即时保存
- MCP 配置即时保存
- 重启后配置不丢失

---

## 🤝 开发团队

- **开发**: Magic&Kiki
- **技术支持**: Python + PyQt6

## 📖 文档

- [发布说明](RELEASE_NOTES_v1.0.0.md) - 版本详细信息
- [打包报告](BUILD_REPORT.md) - 技术细节
- [GitHub 发布指南](GITHUB_RELEASE_GUIDE.md) - 如何发布

## ❓ 常见问题

### Q: 需要安装 Python 吗？
A: 不需要！打包后的 exe 文件是独立的，无需安装任何依赖。

### Q: 配置会丢失吗？
A: 不会。所有配置都会保存到本地数据库，重启后自动加载。

### Q: 支持哪些 AI 服务商？
A: 支持所有 OpenAI 兼容接口的服务商，如 Kimi、DeepSeek、通义千问等。

### Q: 如何反馈问题？
A: 请在 GitHub Issues 中提交问题，我们会尽快处理。

---

**当前版本**: 1.0.0  
**最后更新**: 2026-04-08  
**状态**: ✅ 稳定版
