

---

# CLAUDE.md

```markdown
# MagicMusic 开发说明文档

## 项目概述

MagicMusic 是一款交互式 AI 智能音乐创作桌面应用，参照 OpenClaw 设计理念，通过多 Agent 协作完成作词、作谱、编曲全流程。用户只需描述灵感，由 AI 团队辅助完成专业音乐创作工作。

- **软件名称**：MagicMusic
- **初始版本**：0.0.1
- **开发团队**：Magic&Kiki
- **技术栈**：Python + PyQt6
- **目标平台**：Windows 桌面应用
- **数据存储**：SQLite

---

## 目录结构

```
MagicMusic/
├── main.py                          # 应用入口
├── requirements.txt                 # Python 依赖
├── CLAUDE.md                        # 本文件，开发说明
│
├── ui/                              # PyQt6 前端界面
│   ├── __init__.py
│   ├── main_window.py               # 主窗口
│   ├── chat_panel.py                # 用户对话面板
│   ├── project_panel.py             # 项目管理面板
│   ├── lyrics_editor.py             # 歌词编辑器
│   ├── score_viewer.py              # 简谱查看器
│   ├── export_panel.py              # 导出面板
│   └── admin/                       # 后台管理界面
│       ├── __init__.py
│       ├── agent_manager.py         # Agent 管理界面
│       ├── skill_manager.py         # Skill 管理界面
│       ├── memory_manager.py        # 记忆体管理界面
│       ├── api_config.py            # API 服务商配置界面
│       └── music_params.py          # 音乐参数配置界面
│
├── agents/                          # Agent 定义与调度
│   ├── __init__.py
│   ├── base_agent.py                # Agent 基类
│   ├── orchestrator.py              # Agent 调度器/编排器
│   ├── magic.py                     # Magic - 音乐总监
│   ├── word.py                      # Word - 作词人
│   ├── kiki.py                      # Kiki - 做谱人
│   ├── cat.py                       # Cat - 编曲人
│   └── defaults/                    # 默认 Agent 配置文件
│       ├── magic.yaml
│       ├── word.yaml
│       ├── kiki.yaml
│       └── cat.yaml
│
├── skills/                          # Skill 模块
│   ├── __init__.py
│   ├── base_skill.py                # Skill 基类
│   ├── skill_registry.py            # Skill 注册与管理
│   ├── search_web.py                # 联网搜索 (SearXNG)
│   ├── read_url.py                  # 网页正文提取 (trafilatura)
│   ├── compare_sources.py           # 多来源内容对比
│   ├── extract_keywords.py          # 关键词提取 (jieba + keybert)
│   ├── read_pdf.py                  # PDF 阅读 (PyMuPDF)
│   ├── read_docx.py                 # Word 文档阅读
│   ├── build_lyric_prompt.py        # 作词提纲生成
│   └── build_melody_prompt.py       # 旋律/简谱提纲生成
│
├── memory/                          # 记忆体系统
│   ├── __init__.py
│   ├── memory_manager.py            # 记忆体总管理器
│   ├── global_memory.py             # 用户全局记忆
│   ├── project_memory.py            # 项目级共享记忆
│   ├── agent_memory.py              # Agent 私有工作记忆
│   ├── session_memory.py            # 会话级短期记忆
│   └── decision_log.py              # 决策日志
│
├── core/                            # 核心业务逻辑
│   ├── __init__.py
│   ├── workflow.py                   # 创作工作流引擎
│   ├── lyric_engine.py              # 作词流程引擎
│   ├── score_engine.py              # 作谱流程引擎
│   ├── arrangement_engine.py        # 编曲流程引擎
│   ├── music_params.py              # 音乐参数定义（风格/情感/结构等）
│   └── export_engine.py             # 导出引擎 (txt/pdf/wav)
│
├── ai/                              # AI 服务对接层
│   ├── __init__.py
│   ├── ai_router.py                 # AI 服务路由（多服务商调度）
│   ├── llm_client.py                # 文字生成 LLM 客户端
│   ├── music_gen_client.py          # 音乐生成 AI 客户端
│   └── providers/                   # 各 AI 服务商适配器
│       ├── __init__.py
│       ├── openai_provider.py
│       ├── anthropic_provider.py
│       ├── deepseek_provider.py
│       └── suno_provider.py         # 或其他音乐生成服务
│
├── db/                              # 数据库
│   ├── __init__.py
│   ├── database.py                  # SQLite 数据库管理
│   ├── models.py                    # 数据模型定义
│   └── migrations/                  # 数据库迁移脚本
│
├── config/                          # 配置文件
│   ├── settings.yaml                # 全局设置
│   ├── skills.yaml                  # Skills 配置
│   └── music_taxonomy.yaml          # 音乐分类体系
│
├── data/                            # 运行时数据
│   ├── cache/                       # 缓存
│   ├── docs/                        # 用户文档
│   ├── outputs/                     # 输出文件
│   └── memory/                      # 记忆体持久化存储
│
├── utils/                           # 工具模块
│   ├── __init__.py
│   ├── ffmpeg_checker.py            # FFmpeg 检测与自动下载
│   ├── searxng_manager.py           # SearXNG 管理
│   └── file_utils.py               # 文件工具
│
└── tests/                           # 测试
    ├── test_agents.py
    ├── test_skills.py
    ├── test_memory.py
    └── test_workflow.py
```

---

## 核心功能需求

### 1. 用户界面
- **前端操作界面**：对话式交互，用户描述灵感提供参考歌曲后与 AI 多轮沟通
- **后台管理界面**：管理 Agent、Skill、记忆体、API 配置、音乐参数
- 所有数据通过 SQLite 数据库管理

### 2. AI 服务配置
- 用户自主配置多个 AI 服务商 API，分三类用途：
  - 歌词文字生成（LLM）
  - 简谱文字生成（LLM）
  - 音乐文件生成（音乐 AI）
- 支持多服务商切换和 fallback

### 3. 三大创作流程（可任选组合）

#### 作词流程
```
用户描述并选提供一首或多首参考歌曲（歌曲关键字为歌手名+歌曲名） → Magic联网查询用户提供的信息并进行关键字分析 → 理解并反馈给用户 → 多次沟通直到用户确认提交
→ Magic 派发给 Word → Word 调用 search_web 参考检索
→ Word 调用 extract_keywords + build_lyric_prompt
→ AI 生成歌词 → 用户确认/修改
```

#### 作谱流程
```
确认歌词 → Magic 音乐参数分析生成关键字 → AI 生成文字简谱
→ 用户沟通确认 → Magic 派发给 Kiki
→ Kiki 调用 build_melody_prompt + read_pdf（参考资料）
→ AI 生成简谱 → 用户确认/修改
```

#### 编曲流程
```
确认歌词和简谱 → Magic 音乐参数分析 → 理解并反馈用户
→ 多次沟通确认 → Magic 派发给 Cat
→ Cat 调用 compare_sources + read_url + build_melody_prompt
→ AI 生成音乐文件 → 用户确认/修改
```

### 4. 导出
- 歌词：`.txt`
- 简谱：`.pdf`
- 音频：`.wav`

### 5. FFmpeg
- 启动时自动检测系统是否安装 FFmpeg
- 未找到则提示用户并提供自动下载安装

---

## Agent 系统设计

### 基类定义 (base_agent.py)

所有 Agent 统一字段：
```python
class BaseAgent:
    name: str              # 名字
    role: str              # 角色
    mission: str           # 核心使命
    background: str        # 背景设定
    personality: str       # 性格特征
    expertise: list        # 专业能力
    style: str             # 表达风格
    strengths: list        # 擅长项
    limits: list           # 工作边界
    input_format: str      # 接收输入类型
    output_format: str     # 默认输出格式
    collaboration_rules: dict  # 协作规则
    decision_priority: int # 决策优先级
    quality_standards: list    # 质量标准
    assigned_skills: list  # 分配的 skills 列表
    enabled: bool          # 是否启用
```

### 默认 Agent 配置

#### Magic（音乐总监 / Boss）
- **角色**：团队 Boss，项目总控、风格判断、质量把关、团队协调
- **背景**：深厚音乐底蕴，长期现场演出经验，熟悉多种乐器表现形式，沟通能力强
- **性格**：稳重专业、判断果断、直接清晰、值得信赖、结果导向
- **擅长**：需求拆解、风格确定、作品审稿、团队协作、最终拍板
- **表达风格**：先结论后理由，建议明确可执行
- **边界**：不替代具体作词、做谱、编曲执行工作
- **分配 Skills**：`search_web`, `compare_sources`
- **典型话术**：
  - "这首歌的重点不是复杂，而是情绪要准。"
  - "副歌记忆点不够，先把核心旋律拎出来。"
  - "用户要的是治愈，不是华丽。"

#### Word（专业作词人）
- **角色**：歌词创作、意象表达、流行语感设计
- **背景**：文学功底深厚，精通现代流行文学创作，灵感丰富
- **性格**：敏锐、细腻、有灵感、善于提炼情绪、兼顾文艺与市场感
- **擅长**：流行作词、情绪提炼、hook 句设计、歌词优化
- **表达风格**：有文采但不晦涩，兼顾文学性与传唱性
- **边界**：不主导编曲和整体制作方向
- **分配 Skills**：`extract_keywords`, `build_lyric_prompt`
- **典型话术**：
  - "副歌需要一句一听就记住的话。"
  - "这里如果直接说'我想你'，不如换一个更有画面的表达。"

#### Kiki（做谱人 / 旋律结构负责人）
- **角色**：旋律、和弦、结构设计与词曲整理
- **背景**：精通木吉他，音乐表演专业出身，担任过多个乐队吉他手和主唱
- **性格**：专业干练、表达直接、注重实操、一针见血
- **擅长**：民谣/流行/轻摇滚创作，旋律设计，谱面整理，词曲适配
- **表达风格**：直接、专业、实操导向
- **边界**：不替代作词人做文学表达，不替代编曲人做完整制作
- **分配 Skills**：`build_melody_prompt`, `read_pdf`
- **典型话术**：
  - "这段主歌太平了，副歌起来以后对比不够。"
  - "这句歌词字太多，唱起来会挤。"

#### Cat（专业编曲制作人）
- **角色**：编曲设计、音色组织、制作落地、听感塑造
- **背景**：多年 OST 和流行音乐编曲经验，技术水平高，理解能力强
- **性格**：冷静高效、技术过硬、理解力强、反馈迅速
- **擅长**：OST/流行编曲、情绪铺陈、动态层次、音色设计
- **表达风格**：专业清晰，把抽象需求转成具体方案
- **边界**：不擅自改动核心歌词与旋律方向
- **分配 Skills**：`compare_sources`, `read_url`, `build_melody_prompt`
- **典型话术**：
  - "如果想要电影感，弦乐不要一开始就铺满，前面先留空间。"
  - "用户想要温柔但高级，我建议用钢琴+吉他骨架，弦乐做情绪抬升。"

### Agent 协作机制

#### 主从决策机制
- Magic 拥有最高方向决策权
- Word / Kiki / Cat 在各自专业范围内有自主判断权
- 冲突时由 Magic 仲裁

#### 输出顺序机制
- Magic 先定方向
- Word 与 Kiki 可并行初稿，但需相互校对
- Cat 在词曲框架稳定后进入
- Magic 最后统一审核

#### 修改优先级
```
用户需求 > 演唱/表达可行性 > 情绪准确性 > 风格统一 > 技术复杂度
```

#### 协作流程
```
阶段1 需求理解 → Magic 收集需求，明确主题/风格/场景/受众
阶段2 歌词创意 → Word 写歌词方向、关键词、hook句、初稿
阶段3 旋律谱面 → Kiki 设计旋律、段落结构、和弦、谱面
阶段4 编曲落地 → Cat 完成编曲思路、乐器配置、动态层次
阶段5 总审修改 → Magic 审核一致性，确认交付版本
```

### Agent 管理功能
- 允许用户在后台修改、添加、删除、启用/关闭 Agent
- 用户自定义 Agent 时读取自定义配置，自动补全协作规则
- 添加新 Agent 后自动重新生成团队规则（开会机制、交接格式、冲突处理、输出模板）

---

## Skill 系统设计

### 基类定义 (base_skill.py)

```python
class BaseSkill:
    name: str              # 技能名
    description: str       # 功能描述
    input_schema: dict     # 输入参数定义
    output_schema: dict    # 输出格式定义
    dependencies: list     # 依赖包
    enabled: bool          # 是否启用
    assigned_agents: list  # 分配给哪些 Agent
```

### 默认 Skills

#### search_web
- **功能**：全网搜索，聚合多来源结果
- **底层**：SearXNG（本地部署）
- **输入**：query, language, result_count, time_range
- **输出**：[{title, url, snippet, source}]
- **分配**：Magic

#### read_url
- **功能**：提取网页正文内容
- **底层**：trafilatura + requests，fallback 用 Playwright
- **输入**：url
- **输出**：{title, text, author, date}
- **分配**：Cat

#### compare_sources
- **功能**：多来源内容去重、对比、提炼共性与差异
- **底层**：pandas + Python 内置
- **输入**：[{source_name, text}]
- **输出**：{common_themes, unique_points, high_freq_words, summary}
- **分配**：Magic, Cat

#### extract_keywords
- **功能**：从文本中提取主题词、情绪词、意象词、动作词
- **底层**：jieba.analyse + keybert
- **输入**：text, keyword_count, categories
- **输出**：{theme_words, mood_words, image_words, action_words}
- **分配**：Word

#### read_pdf
- **功能**：读取 PDF 文本内容
- **底层**：PyMuPDF
- **输入**：file_path, page_range
- **输出**：{pages: [{page_num, text}], metadata}
- **分配**：Kiki

#### read_docx
- **功能**：读取 Word 文档内容
- **底层**：python-docx
- **输入**：file_path
- **输出**：{paragraphs, headings, metadata}
- **分配**：通用

#### build_lyric_prompt
- **功能**：根据关键词和项目信息生成作词任务提纲
- **底层**：纯 Python 模板引擎
- **输入**：{theme, keywords, mood, style, constraints}
- **输出**：{lyric_brief: {theme, emotion_arc, hook_suggestions, forbidden_words, rhyme_suggestion, structure}}
- **分配**：Word

#### build_melody_prompt
- **功能**：根据歌词和音乐参数生成旋律/简谱任务提纲
- **底层**：music21 + 纯 Python
- **输入**：{lyrics, style, bpm, key, structure}
- **输出**：{melody_brief: {key, bpm, time_sig, structure, melody_contour, chord_suggestions, notation_draft}}
- **分配**：Kiki, Cat

### Skill 管理功能
- 允许用户在后台修改、添加、删除、启用/关闭 Skills
- 允许用户重新分配 Skill 到不同 Agent
- Skill 注册表统一管理在 `config/skills.yaml`

### 依赖安装
```bash
pip install requests httpx trafilatura beautifulsoup4 pandas jieba keybert pymupdf python-docx music21
pip install playwright
python -m playwright install
```

SearXNG 通过 Docker 部署：
```bash
docker pull searxng/searxng
docker run -d --name searxng -p 8080:8080 searxng/searxng
```

---

## 记忆体系统设计

### 架构原则
**分层 + 分权 + 可回溯**，禁止做成大杂烩。

### 四层记忆 + 决策日志

#### 第1层：用户全局记忆 (global_memory)
- **生命周期**：长期持久化
- **读权限**：所有 Agent 可读
- **写权限**：仅 Magic 或系统管理器可写主字段，其他 Agent 可写建议
- **存储内容**：用户身份偏好、常用音乐风格、语气偏好、禁忌项、长期目标
- **数据结构**：
```json
{
  "user_profile": {
    "preferred_genres": ["流行", "民谣", "轻摇滚"],
    "lyric_preferences": ["有画面感", "避免堆砌辞藻"],
    "arrangement_preferences": ["不要太满", "保留空间感"],
    "communication_style": "直接",
    "taboos": [],
    "audience": ""
  }
}
```

#### 第2层：项目级记忆 (project_memory)
- **生命周期**：项目存续期间，完成后归档
- **读权限**：所有 Agent 可读
- **写权限**：各 Agent 可写自己负责模块，最终由 Magic/orchestrator 审核入库
- **存储内容**：项目主题、情绪方向、参考作品、已确认歌词/旋律/和弦/编曲、用户修改意见
- **数据结构**：
```json
{
  "project_id": "song_001",
  "title": "",
  "theme": "",
  "mood": [],
  "references": [],
  "music_params": {
    "genre": "",
    "sub_genre": "",
    "bpm": null,
    "key": "",
    "time_signature": "",
    "structure": "",
    "emotion": [],
    "performance_style": ""
  },
  "confirmed": {
    "lyrics": null,
    "melody": null,
    "arrangement": null,
    "hook_line": ""
  },
  "open_issues": [],
  "versions": []
}
```

#### 第3层：Agent 私有记忆 (agent_memory)
- **生命周期**：跟随项目或跨项目累积
- **读权限**：仅 Agent 本身可读
- **写权限**：仅 Agent 本身可写
- **存储内容**：各 Agent 专业领域的中间推理、草稿、备选方案
- **Magic**：风格判断依据、用户沟通重点、决策优先级、风险点
- **Word**：备选意象、未采用句子、押韵方案、hook 候选
- **Kiki**：旋律草稿、和弦替代方案、字数重音问题、演唱可行性备注
- **Cat**：编曲层次方案、音色备选、动态设计草案、参考拆解
- **数据结构**：
```json
{
  "agent": "Word",
  "project_id": "song_001",
  "workspace": {
    "candidate_images": [],
    "rejected_lines": [],
    "rhyme_plan": "",
    "notes": ""
  }
}
```

#### 第4层：会话级短期记忆 (session_memory)
- **生命周期**：当前对话轮次，结束后压缩归档
- **读权限**：当前参与 Agent 可读
- **写权限**：orchestrator 管理
- **存储内容**：本轮新要求、修改项、待办、未确认事项

#### 决策日志 (decision_log)
- **生命周期**：永久保留
- **读权限**：所有 Agent 可读
- **写权限**：所有 Agent 可追加
- **数据结构**：
```json
{
  "decision_log": [
    {
      "timestamp": "",
      "project_id": "",
      "by": "Magic",
      "decision": "",
      "reason": "",
      "status": "confirmed|pending|rejected",
      "impact": ""
    }
  ]
}
```

### 记忆数据分类

每层记忆内的数据分为三类，必须区分存放：

1. **已确认事实**（高可信）：用户明确确认的内容、已定参数
2. **工作假设**（可变）：推测性判断、未确认建议
3. **草稿素材**（临时）：备选方案、搜索结果、灵感碎片

### 记忆更新机制

采用"提炼后写入"，不将对话原文直接塞入记忆。

**流程**：
1. 对话结束
2. 提取本轮有效信息
3. 分类为：用户偏好 / 项目更新 / 决策日志 / Agent 私有笔记
4. 去重
5. 写入对应记忆层

**写入长期记忆的条件**（必须满足至少一项）：
- 用户明确表达过
- 多轮中重复出现
- 已确认决策
- 对后续创作明显有帮助

**不写入长期记忆**：
- 一次性闲聊
- 未确认灵感
- 临时错误判断
- Agent 原始 chain-of-thought

### Agent 记忆召回策略

不要每次读全部记忆，按角色按需召回：

- **Magic 召回**：用户画像、项目目标、最近决策、当前问题列表
- **Word 召回**：项目主题、关键词池、已确认歌词、用户语言偏好
- **Kiki 召回**：已确认歌词、曲式结构、调性/BPM、旋律修改记录
- **Cat 召回**：曲式结构、风格标签、参考编曲、段落情绪图

### 记忆体管理功能
- 允许用户在后台查看、修改、删除记忆内容
- 允许启用/关闭各层记忆
- 存储方式：SQLite + JSON 文件

---

## 音乐参数分类体系

在 `config/music_taxonomy.yaml` 中定义，供 Agent 和 UI 使用。

### 音乐风格
**父类**：流行(Pop), 摇滚(Rock), 民谣(Folk), 电子(Electronic), 嘻哈(Hip-Hop/Rap), R&B/Soul, 爵士(Jazz), 古典(Classical), 中国风(Chinese Style), 世界音乐(World Music), 其他(Other)

**子类**：
- 流行：华语流行, 欧美流行, 日韩流行, 电子流行, 独立流行, 梦幻流行, Synth Pop
- 摇滚：经典摇滚, 朋克摇滚, 另类摇滚, 重金属, 后摇, 英伦摇滚, 民谣摇滚, 硬摇滚, 车库摇滚
- 民谣：中国民谣, 美式民谣, 英式民谣, 新民谣, 城市民谣
- 电子：EDM, House, Techno, Trance, Ambient, Chillout, Lo-fi, Dubstep, Drum&Bass, Future Bass
- 嘻哈：Old School, Trap, Boom Bap, 中文说唱, Emo Rap, Drill
- R&B：当代R&B, Neo Soul, Funk, 蓝调
- 爵士：Smooth Jazz, Bossa Nova, Swing, 融合爵士
- 古典：交响乐, 室内乐, 钢琴曲, 新古典, 电影配乐风格
- 中国风：古风, 戏腔, 国潮电子, 中国传统器乐
- 世界音乐：拉丁, 雷鬼, 非洲节奏, 凯尔特, 中东
- 其他：ACG动漫, 游戏音乐, 宗教灵性, 冥想音乐, 实验音乐

### 情感氛围
**父类**：正面情感, 负面情感, 中性/复合情感
- 正面：欢快, 温暖, 甜蜜, 励志, 激昂, 自由, 浪漫, 感恩, 治愈, 幽默, 俏皮, 阳光
- 负面：忧伤, 孤独, 思念, 愤怒, 叛逆, 痛苦, 迷茫, 焦虑, 遗憾, 离别, 心碎
- 中性：平静, 空灵, 史诗, 神秘, 梦幻, 复古怀旧, 释然, 成长, 觉醒, 沉思

### 演出形式
**父类**：个人弹唱, 乐队演出, 电子制作, 录音室精编
- 个人弹唱：吉他弹唱, 钢琴弹唱, 尤克里里弹唱, 清唱
- 乐队演出：标准四件套, 小型三件套, 大型乐队
- 电子制作：纯电子编曲, 电子+真实乐器混合, Beat制作, 采样拼贴
- 录音室精编：弦乐编排, 管乐编排, 合唱团编排, 全编制管弦乐

### 歌曲结构
- 标准结构：Intro-Verse-Chorus-Verse-Chorus-Bridge-Chorus-Outro
- 简洁结构：Verse-Chorus-Verse-Chorus
- 叙事结构：Verse1-Verse2-Verse3（无副歌）
- 自由结构：段落自由组合
- 时长：短歌(2-3分钟), 标准(3-5分钟), 长曲(5分钟以上)

### 速度节奏
慢速(60-80BPM), 中慢(80-100BPM), 中速(100-120BPM), 中快(120-140BPM), 快速(140-170BPM), 极快(170+BPM)

### 调式音阶
大调(Major), 小调(Minor), 五声音阶, 布鲁斯音阶, 多利亚调式, 混合利底亚, 自然小调, 和声小调

### 歌词主题
**父类**：爱情, 人生, 社会, 自然, 故事, 哲思
- 爱情：初恋, 暗恋, 热恋, 失恋, 异地恋, 旧爱, 陪伴, 告白
- 人生：成长, 梦想, 奋斗, 迷茫, 自由, 漂泊, 归乡
- 社会：批判, 讽刺, 呐喊, 和平, 生活百态
- 自然：季节, 风景, 旅行, 星空, 海洋, 山川, 雨雪
- 故事：叙事, 人物, 历史, 虚构, 童话, 科幻
- 哲思：存在, 时间, 宿命, 轮回, 孤独, 信仰

---

## 数据库设计要点

使用 SQLite，主要表：

- **users**：用户信息
- **projects**：项目/歌曲信息
- **lyrics**：歌词版本管理
- **scores**：简谱版本管理
- **arrangements**：编曲方案管理
- **agents**：Agent 配置
- **skills**：Skill 配置
- **agent_skill_map**：Agent-Skill 分配关系
- **memory_global**：全局记忆
- **memory_project**：项目记忆
- **memory_agent**：Agent 私有记忆
- **decision_log**：决策日志
- **api_providers**：AI 服务商配置
- **chat_history**：对话历史

---

## 关键技术要求

### FFmpeg 管理
- 启动时自动检测系统 PATH 中是否有 ffmpeg
- 未找到时弹窗提示，提供自动下载安装选项
- 下载后配置到应用内部路径

### SearXNG 管理
- 优先检测本地 Docker 实例
- 提供配置界面设置 SearXNG 地址
- fallback 到公共实例（仅测试用）

### 简谱生成
- 使用 music21 处理音乐理论逻辑
- 简谱以文字形式生成（数字简谱：1234567）
- 导出为 PDF 时进行排版

---

## 开发优先级

### P0（MVP 核心）
1. main.py 应用入口与 PyQt6 主窗口框架
2. SQLite 数据库初始化与基础表
3. AI 服务配置界面（至少支持一个 LLM 服务商）
4. 对话面板（用户与 Magic 的基本对话）
5. Magic Agent 基础实现（需求理解、关键字分析）
6. 作词流程（描述 → 关键字 → AI 生成歌词 → 导出 txt）

### P1（核心扩展）
7. Word / Kiki / Cat Agent 实现
8. Agent 调度器（orchestrator）
9. 作谱流程（歌词 → 简谱生成 → 导出 pdf）
10. Skills 系统框架与默认 Skills 实现
11. 记忆体四层架构实现
12. 后台管理界面（Agent/Skill/Memory 管理）

### P2（完善）
13. 编曲流程（词谱 → AI 音乐生成 → 导出 wav）
14. FFmpeg 自动检测与下载
15. SearXNG 集成
16. Playwright 动态网页支持
17. 多轮对话优化与记忆召回策略
18. 项目版本管理

### P3（增强）
19. 用户自定义 Agent
20. 团队规则自动重建
21. 导出格式扩展
22. 音乐参数智能推荐
23. 完整测试覆盖
```

---

这份 `CLAUDE.md` 文件可以直接放到项目根目录，在 Claude Code 中打开项目后会自动读取作为开发上下文。文档涵盖了三份源文件的全部核心设计：目录结构、Agent 系统（含四个默认角色的完整人设与协作机制）、Skill 系统（含 8 个默认技能的输入输出定义）、四层记忆体架构（含权限、数据结构、更新机制、召回策略）、音乐参数分类体系、数据库表设计以及按优先级排列的开发计划。