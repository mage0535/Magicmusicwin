# GitHub 发布步骤清单

## 发布前准备

- [ ] 确认版本号为 1.0.0 (ui/main_window.py)
- [ ] 确认所有测试通过
- [ ] 确认打包成功 (dist/MagicMusic.exe)
- [ ] 更新 README.md
- [ ] 更新 RELEASE_NOTES.md

## 步骤 1: 创建 GitHub 仓库

1. 访问 https://github.com
2. 点击右上角 "+" → "New repository"
3. 填写信息：
   - Repository name: `MagicMusic`
   - Description: `AI 智能音乐创作桌面应用`
   - Visibility: `Public`
   - ❌ 不要勾选 "Initialize this repository with a README"
4. 点击 "Create repository"

## 步骤 2: 推送代码到 GitHub

```bash
# 进入项目目录
cd D:\Onedrive\test\projects\Magicmusicwin

# 查看当前状态
git status

# 添加所有文件
git add .

# 提交更改
git commit -m "Release version 1.0.0

Features:
- Complete AI music creation system
- MCP manager implementation
- Database path fix
- Configuration persistence fix
- Improved error handling
- UI/UX optimizations"

# 添加远程仓库（替换 YOUR_USERNAME）
git remote add origin https://github.com/YOUR_USERNAME/MagicMusic.git

# 推送到 GitHub
git push -u origin master
```

## 步骤 3: 验证推送成功

1. 刷新 GitHub 仓库页面
2. 确认所有文件已上传
3. 检查 README.md 显示正常

## 步骤 4: 上传 Release 文件

### 方式 A: 使用 Web 界面

1. 访问 `https://github.com/YOUR_USERNAME/MagicMusic/releases`
2. 点击 "Create a new release"
3. 填写信息：
   - **Tag version**: `v1.0.0`
   - **Release title**: `MagicMusic v1.0.0`
   - **Description**: (复制 RELEASE_NOTES_v1.0.0.md 内容)
   - ✅ 勾选 "Set as the latest release"
4. 上传文件：
   - 拖拽 `dist/MagicMusic.exe` 到上传区域
   - 或点击选择文件
5. 点击 "Publish release"

### 方式 B: 使用 GitHub CLI

```bash
# 安装 GitHub CLI (如未安装)
# 访问 https://cli.github.com/

# 登录
gh auth login

# 创建 Release
gh release create v1.0.0 ^
  --title "MagicMusic v1.0.0" ^
  --notes-file RELEASE_NOTES_v1.0.0.md ^
  --latest ^
  dist/MagicMusic.exe
```

## 步骤 5: 验证 Release

1. 访问 Release 页面
2. 确认文件已上传
3. 下载测试 exe 文件
4. 确认可以正常运行

## 步骤 6: 通知用户

创建 Announcement:
- GitHub Discussions
- 项目文档
- 社交媒体（可选）

## 发布后检查

- [ ] 代码已推送到 GitHub
- [ ] Release 已创建
- [ ] 可执行文件已上传
- [ ] 下载链接有效
- [ ] README 显示正常
- [ ] 版本号正确

## 常用命令

```bash
# 查看远程仓库
git remote -v

# 查看分支
git branch -a

# 拉取最新代码
git pull origin master

# 查看提交历史
git log --oneline

# 查看标签
git tag -l
```

## 后续更新流程

### 小版本更新 (1.0.1)

1. 修复 Bug
2. 更新版本号
3. 重新打包
4. 创建新 Release: `v1.0.1`

### 次版本更新 (1.1.0)

1. 添加新功能
2. 更新版本号
3. 更新文档
4. 重新打包
5. 创建新 Release: `v1.1.0`

### 主版本更新 (2.0.0)

1. 重大功能更新
2. 更新版本号
3. 更新所有文档
4. 重新打包
5. 创建新 Release: `v2.0.0`

## 注意事项

### 不要上传的文件

- `dist/` 目录（除了 Release 文件）
- `build/` 目录
- `data/` 目录
- `api.txt` (敏感信息)
- `venv/` 目录

### Release 命名规范

- 使用语义化版本：`主版本。次版本。修订号`
- Tag 格式：`v` + 版本号 (如 `v1.0.0`)
- Release 标题：`MagicMusic` + `版本号`

### 最佳实践

- 每个 Release 都要有详细的发布说明
- 只上传最终的 exe 文件
- 定期清理旧的测试文件
- 保持 README 更新

## 故障排除

### Q: 推送失败 "Permission denied"
A: 确认仓库 URL 正确，或有写入权限

### Q: Release 上传失败
A: 检查文件大小，网络是否稳定

### Q: 文件太大无法上传
A: 使用 Git LFS 或分割文件

---

**创建日期**: 2026-04-08  
**版本**: 1.0.0  
**状态**: ✅ 就绪
