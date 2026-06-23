# AgiQuant Git 工作流

**版本**：V1.0
**制定日期**：2026年6月19日


## 一、概述

本文档定义 AgiQuant 项目的 Git 分支策略、提交规范和协作流程，确保团队开发的一致性和代码质量。


## 二、分支策略

### 2.1 长期分支

| 分支 | 说明 | 用途 |
|------|------|------|
| `master` / `main` | 主分支 | 生产环境代码，始终保持稳定 |
| `develop` | 开发分支 | 日常开发集成分支 |

### 2.2 临时分支

| 分支类型 | 命名规范 | 示例 | 说明 |
|----------|----------|------|------|
| 功能分支 | `feat/<功能名称>` | `feat/ma_cross_strategy` | 新功能开发 |
| 修复分支 | `fix/<问题描述>` | `fix/database_connection` | Bug 修复 |
| 文档分支 | `docs/<文档名称>` | `docs/api_documentation` | 文档更新 |
| 发布分支 | `release/<版本号>` | `release/v5.3.0` | 版本发布准备 |

### 2.3 分支生命周期

```
master
  │
  ├── develop
  │     ├── feat/xxx  ────┐
  │     ├── fix/xxx   ────┤
  │     └── docs/xxx  ────┘
  │                       │
  └── release/vX.X.X  ←───┘
```


## 三、提交规范

### 3.1 提交信息格式

```
<type>(<scope>): <subject>

<body>

<footer>
```

### 3.2 Type 类型

| Type | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat(strategy): 添加双均线交叉策略` |
| `fix` | Bug 修复 | `fix(data): 修复内置数据源日期解析错误` |
| `docs` | 文档更新 | `docs(api): 更新 WebSocket 接口文档` |
| `style` | 代码格式 | `style(core): 使用 Black 格式化代码` |
| `refactor` | 代码重构 | `refactor(storage): 重构数据库管理器使用 ORM` |
| `test` | 测试相关 | `test(strategy): 添加双均线策略单元测试` |
| `chore` | 构建/工具 | `chore(deps): 升级 FastAPI 到 0.115.0` |

### 3.3 提交信息示例

```
feat(strategy): 添加江恩时间周期策略

实现基于江恩时间周期理论的策略：
- 支持 7/14/21/28/30/45/60/90/120/180/270/360 天周期
- 支持多周期共振检测
- 集成到策略插件系统

Closes #45
```

### 3.4 提交规范

| 规范 | 说明 |
|------|------|
| 原子提交 | 每次提交只做一件事 |
| 完整提交 | 提交应包括代码、测试、文档 |
| 不提交未完成代码 | 功能未完成不要提交 |
| 不提交调试代码 | 移除 print 等调试语句 |
| 不提交敏感信息 | 密码、密钥等不要提交 |


## 四、分支操作流程

### 4.1 新建功能分支

```bash
# 从 develop 分支创建功能分支
git checkout develop
git pull origin develop
git checkout -b feat/my_new_feature
```

### 4.2 提交代码

```bash
# 查看修改状态
git status

# 添加修改文件
git add src/ test/

# 提交代码
git commit -m "feat(module): 添加新功能描述"

# 推送到远程
git push origin feat/my_new_feature
```

### 4.3 合并到 develop

```bash
# 切换到 develop
git checkout develop
git pull origin develop

# 合并功能分支
git merge feat/my_new_feature

# 推送
git push origin develop

# 删除本地分支
git branch -d feat/my_new_feature
```

### 4.4 创建 Pull Request（推荐）

1. 在 Gitee 上创建 Pull Request
2. 填写 PR 描述：
   - 变更内容
   - 测试结果
   - 相关 Issue
3. 指定 Reviewers
4. 通过审查后合并


## 五、版本发布流程

### 5.1 发布准备

```bash
# 从 develop 创建发布分支
git checkout develop
git pull origin develop
git checkout -b release/v5.3.0

# 更新版本号
# 修改 setup.py 中的 version
# 修改 docs/ 中的版本信息

# 提交版本更新
git add .
git commit -m "chore(release): 版本升级到 v5.3.0"
```

### 5.2 发布测试

```bash
# 运行完整测试
pytest

# 修复测试中发现的问题
git add .
git commit -m "fix: 修复发布前发现的问题"
```

### 5.3 合并到 master

```bash
# 切换到 master
git checkout master
git pull origin master

# 合并发布分支
git merge release/v5.3.0

# 打标签
git tag -a v5.3.0 -m "Release v5.3.0"

# 推送
git push origin master
git push origin v5.3.0
```

### 5.4 同步到 develop

```bash
# 切换到 develop
git checkout develop
git pull origin develop

# 合并 master 变更
git merge master

# 推送
git push origin develop

# 删除发布分支
git branch -d release/v5.3.0
```


## 六、常用命令速查

| 命令 | 说明 |
|------|------|
| `git status` | 查看修改状态 |
| `git diff` | 查看修改内容 |
| `git add .` | 添加所有修改 |
| `git commit -m "message"` | 提交代码 |
| `git pull origin <branch>` | 拉取远程分支 |
| `git push origin <branch>` | 推送到远程分支 |
| `git checkout -b <branch>` | 创建并切换到新分支 |
| `git merge <branch>` | 合并分支 |
| `git branch -d <branch>` | 删除本地分支 |
| `git log --oneline` | 查看提交历史 |


## 七、Gitee 协作规范

### 7.1 Issue 管理

| 标签 | 说明 |
|------|------|
| `bug` | Bug 报告 |
| `feature` | 新功能请求 |
| `enhancement` | 功能增强 |
| `documentation` | 文档相关 |
| `question` | 问题咨询 |
| `help wanted` | 需要帮助 |

### 7.2 PR 审查要点

| 审查项 | 说明 |
|--------|------|
| 代码风格 | 符合代码规范 |
| 功能正确 | 功能按预期工作 |
| 测试覆盖 | 有对应的测试 |
| 文档更新 | 相关文档已更新 |
| 无安全风险 | 无硬编码密码/密钥 |
| 性能影响 | 无明显性能问题 |

---
