# GitHub 发布指南

## 快速发布步骤

### 1️⃣ 创建 GitHub 仓库

1. 访问 https://github.com
2. 点击右上角 "+" → "New repository"
3. 填写信息：
   - **仓库名**: `MagicMusic`
   - **描述**: `AI-Powered Music Creation Platform`
   - **可见性**: `Public` (公开)
   - ❌ **不要**勾选 "Initialize with README"
4. 点击 "Create repository"

### 2️⃣ 推送代码

```bash
cd D:\Onedrive\test\projects\Magicmusicwin

# 添加所有文件
git add .

# 提交
git commit -m "Release version 1.0.0"

# 添加远程仓库（替换 YOUR_USERNAME）
git remote add origin https://github.com/YOUR_USERNAME/MagicMusic.git

# 推送
git push -u origin master
```

### 3️⃣ 创建 Release

1. 访问：`https://github.com/YOUR_USERNAME/MagicMusic/releases`
2. 点击 "Create a new release"
3. 填写：
   - **Tag version**: `v1.0.0`
   - **Release title**: `MagicMusic v1.0.0`
   - **Description**: 复制 RELEASE_NOTES_v1.0.0.md 内容
4. 上传文件：拖拽 `dist/MagicMusic.exe`
5. ✅ 勾选 "Set as the latest release"
6. 点击 "Publish release"

## 文件说明

### ✅ 应该包含的文件

- `README.md` - 英文主页
- `README.zh-CN.md` - 中文主页
- `RELEASE_NOTES_v1.0.0.md` - 发布说明
- `GITHUB_RELEASE_GUIDE.md` - 本指南
- `main.py` - 程序入口
- `requirements.txt` - Python 依赖
- `.gitignore` - Git 忽略文件
- 所有源代码目录（agents, ai, core, db, mcp, skills, ui, memory）

### ❌ 不应该包含的文件

- `data/` - 数据库文件（已在 .gitignore 中）
- `dist/` - 打包输出（已在 .gitignore 中）
- `build/` - 构建临时文件（已在 .gitignore 中）
- `api.txt` - API 密钥（敏感信息，已在 .gitignore 中）
- `*.pyc`, `__pycache__/` - Python 缓存（已在 .gitignore 中）

## 文档结构

```
MagicMusic/
├── README.md                    # 英文主页（GitHub 默认显示）
├── README.zh-CN.md              # 中文主页
├── RELEASE_NOTES_v1.0.0.md      # 版本发布说明
├── GITHUB_RELEASE_GUIDE.md      # GitHub 发布指南
├── .gitignore                   # Git 忽略配置
├── requirements.txt             # Python 依赖
├── main.py                      # 程序入口
└── [源代码目录...]
```

## README 文件说明

### README.md（英文主页）

- GitHub 默认显示的文档
- 使用英文编写
- 包含完整的项目介绍、安装说明、使用指南
- 提供切换到中文版的链接：`[中文](README.zh-CN.md)`

### README.zh-CN.md（中文主页）

- 中文用户专用文档
- 使用中文编写
- 内容与英文版一致
- 提供切换到英文版的链接：`[English](README.md)`

### 语言切换链接

两个 README 文件的顶部都有语言切换链接：

```markdown
[English](README.md) | [中文](README.zh-CN.md)
```

用户点击即可切换到对应语言的文档。

## 注意事项

### 敏感信息

- ❌ 不要上传 `api.txt` 文件
- ❌ 不要上传包含 API Key 的配置文件
- ✅ 使用环境变量或本地配置文件

### Release 文件

- ✅ 只上传 `dist/MagicMusic.exe` 到 Release
- ❌ 不要将 exe 文件提交到代码仓库
- ✅ 使用 GitHub Releases 分发二进制文件

### 版本号

- 确保 `main.py` 中的版本号与 Release tag 一致
- 当前版本：`1.0.0`

## 验证清单

发布前检查：

- [ ] README.md 和 README.zh-CN.md 已更新
- [ ] 版本号已更新为 1.0.0
- [ ] 所有临时文件已删除
- [ ] .gitignore 配置正确
- [ ] 代码可以正常运行
- [ ] 测试过 exe 文件可以运行

## 后续更新

### 发布新版本

1. 更新版本号（main.py, ui/main_window.py）
2. 更新 RELEASE_NOTES.md
3. 重新打包 exe
4. 创建新的 GitHub Release

### 版本命名

- **主版本号**: 重大功能更新 (1.0.0 → 2.0.0)
- **次版本号**: 新功能添加 (1.0.0 → 1.1.0)
- **修订号**: Bug 修复 (1.0.0 → 1.0.1)

---

**最后更新**: 2026-04-08  
**版本**: 1.0.0
