# AgiQuant 服务管理脚本使用指南

**更新时间**: 2026-06-23  
**版本**: v1.0

## 📋 概述

AgiQuant系统提供了三个服务管理脚本，位于 `sh/` 目录下，用于统一管理前后端服务。

```
sh/
├── manage.sh          # 统一管理服务（推荐）⭐
├── agiquant.sh        # 后端服务管理
└── web.sh             # 前端服务管理
```

---

## 🚀 快速开始

### 方式一：使用统一管理脚本（推荐）

```bash
# 一键启动所有服务
./sh/manage.sh start

# 一键停止所有服务
./sh/manage.sh stop

# 查看所有服务状态
./sh/manage.sh status

# 重启所有服务
./sh/manage.sh restart
```

### 方式二：分别管理前后端

```bash
# 只启动后端
./sh/manage.sh start backend

# 只启动前端
./sh/manage.sh start frontend

# 查看后端日志
./sh/manage.sh logs 100 backend
```

---

## 📖 详细用法

### 1. 统一管理脚本 (manage.sh) ⭐推荐

#### 基本命令

```bash
# 显示帮助
./sh/manage.sh help

# 启动服务
./sh/manage.sh start [backend|frontend|all]

# 停止服务
./sh/manage.sh stop [backend|frontend|all]

# 重启服务
./sh/manage.sh restart [backend|frontend|all]

# 查看状态
./sh/manage.sh status [backend|frontend|all]

# 查看日志
./sh/manage.sh logs [行数] [backend|frontend|all]

# 构建前端
./sh/manage.sh build frontend

# 安装依赖
./sh/manage.sh install frontend
```

#### 常用示例

```bash
# 一键启动前后端
./sh/manage.sh start

# 只重启后端
./sh/manage.sh restart backend

# 查看后端最近100行日志
./sh/manage.sh logs 100 backend

# 查看前端实时日志
./sh/web.sh logs -f

# 构建前端生产版本
./sh/manage.sh build frontend

# 查看所有服务状态
./sh/manage.sh status all
```

---

### 2. 后端服务脚本 (agiquant.sh)

#### 基本命令

```bash
# 启动后端
./sh/agiquant.sh start

# 停止后端
./sh/agiquant.sh stop

# 重启后端
./sh/agiquant.sh restart

# 查看状态
./sh/agiquant.sh status

# 查看日志
./sh/agiquant.sh logs [行数]
./sh/agiquant.sh logs -f     # 实时跟踪

# 查看信息
./sh/agiquant.sh info
```

#### 配置说明

- **PID文件**: `~/dev/app/run/agiquant.pid`
- **日志文件**: `~/dev/app/logs/trading.log`
- **访问地址**: http://localhost:8000
- **API文档**: http://localhost:8000/docs

---

### 3. 前端服务脚本 (web.sh)

#### 基本命令

```bash
# 启动前端
./sh/web.sh start

# 停止前端
./sh/web.sh stop

# 重启前端
./sh/web.sh restart

# 查看状态
./sh/web.sh status

# 查看日志
./sh/web.sh logs [行数]
./sh/web.sh logs -f          # 实时跟踪

# 构建生产版本
./sh/web.sh build

# 安装依赖
./sh/web.sh install
```

#### 配置说明

- **PID文件**: `~/dev/app/run/agiquant-web.pid`
- **日志文件**: `~/dev/app/logs/agiquant-web.log`
- **访问地址**: http://localhost:3000
- **端口**: 3000

---

## 💡 使用场景

### 场景1：日常开发

```bash
# 早上上班，一键启动所有服务
./sh/manage.sh start

# 工作中查看后端日志
./sh/manage.sh logs 50 backend

# 下班时一键停止
./sh/manage.sh stop
```

### 场景2：故障排查

```bash
# 查看所有服务状态
./sh/manage.sh status all

# 查看后端详细日志
./sh/manage.sh logs 200 backend

# 重启后端服务
./sh/manage.sh restart backend
```

### 场景3：部署更新

```bash
# 停止所有服务
./sh/manage.sh stop

# 更新代码后重新安装依赖
./sh/manage.sh install frontend

# 构建前端生产版本
./sh/manage.sh build frontend

# 重新启动所有服务
./sh/manage.sh start
```

### 场景4：单独调试

```bash
# 只启动后端（调试API）
./sh/manage.sh start backend

# 只启动前端（调试UI）
./sh/manage.sh start frontend

# 实时跟踪前端日志
./sh/web.sh logs -f
```

---

## 🔧 高级用法

### 1. 日志管理

```bash
# 查看后端最近100行日志
./sh/manage.sh logs 100 backend

# 查看前端最近50行日志
./sh/manage.sh logs 50 frontend

# 同时查看前后端日志
./sh/manage.sh logs 50 all

# 实时跟踪后端日志
./sh/agiquant.sh logs -f

# 实时跟踪前端日志
./sh/web.sh logs -f
```

### 2. 服务监控

```bash
# 检查后端是否运行
./sh/agiquant.sh status

# 检查前端是否运行
./sh/web.sh status

# 检查所有服务
./sh/manage.sh status all
```

### 3. 构建部署

```bash
# 安装前端依赖
./sh/web.sh install

# 构建前端生产版本
./sh/web.sh build

# 或使用统一脚本
./sh/manage.sh build frontend
```

---

## 📊 服务架构

```
┌─────────────────────────────────────┐
│       AgiQuant 量化交易系统           │
├─────────────────────────────────────┤
│                                     │
│  前端服务 (web.sh)                   │
│  ├─ Vue 3 + Vite                    │
│  ├─ 端口: 3000                      │
│  └─ PID: ~/dev/app/run/agiquant-web.pid │
│                                     │
│  后端服务 (agiquant.sh)              │
│  ├─ FastAPI + Uvicorn               │
│  ├─ 端口: 8000                      │
│  └─ PID: ~/dev/app/run/agiquant.pid     │
│                                     │
│  统一管理 (manage.sh)                │
│  └─ 协调前后端启停                   │
│                                     │
└─────────────────────────────────────┘
```

---

## ⚠️ 注意事项

### 1. 端口占用

如果端口被占用，脚本会自动检测并提示：

```bash
# 检查端口占用
lsof -i:3000  # 前端
lsof -i:8000  # 后端

# 强制停止占用进程
kill -9 $(lsof -ti:3000)
```

### 2. 依赖检查

首次使用前，确保已安装依赖：

```bash
# 安装前端依赖
./sh/web.sh install

# 检查后端Python环境
python3 --version
pip3 list | grep fastapi
```

### 3. 日志清理

定期清理日志文件：

```bash
# 清空后端日志
> ~/dev/app/logs/trading.log

# 清空前端日志
> ~/dev/app/logs/agiquant-web.log
```

### 4. PID文件清理

如果服务异常退出，可能需要手动清理PID文件：

```bash
# 清理后端PID
rm -f ~/dev/app/run/agiquant.pid

# 清理前端PID
rm -f ~/dev/app/run/agiquant-web.pid
```

---

## 🐛 常见问题

### Q1: 服务启动失败？

```bash
# 1. 检查日志
./sh/manage.sh logs 50 backend
./sh/manage.sh logs 50 frontend

# 2. 检查端口占用
lsof -i:8000
lsof -i:3000

# 3. 检查依赖
./sh/web.sh install
```

### Q2: 如何修改端口？

**前端端口**：编辑 `src/web/vite.config.ts`
```typescript
server: {
  port: 3000,  // 修改这里
}
```

**后端端口**：编辑 `sh/agiquant.sh`
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000  # 修改端口
```

### Q3: 如何在后台运行？

脚本默认就是后台运行，使用 `nohup` 和 `&` 实现。

### Q4: 如何开机自启？

创建 systemd 服务文件（需要root权限）：

```bash
sudo nano /etc/systemd/system/agiquant.service
```

内容：
```ini
[Unit]
Description=AgiQuant Service
After=network.target

[Service]
Type=forking
User=liebin
WorkingDirectory=/home/liebin/dev/git/agiquant
ExecStart=/home/liebin/dev/git/agiquant/sh/manage.sh start
ExecStop=/home/liebin/dev/git/agiquant/sh/manage.sh stop
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

启用服务：
```bash
sudo systemctl enable agiquant
sudo systemctl start agiquant
```

---

## 📝 脚本对比

| 功能 | manage.sh | agiquant.sh | web.sh |
|------|-----------|-------------|--------|
| 启动服务 | ✅ | ✅ | ✅ |
| 停止服务 | ✅ | ✅ | ✅ |
| 重启服务 | ✅ | ✅ | ✅ |
| 查看状态 | ✅ | ✅ | ✅ |
| 查看日志 | ✅ | ✅ | ✅ |
| 构建前端 | ✅ | ❌ | ✅ |
| 安装依赖 | ✅ | ❌ | ✅ |
| 同时管理 | ✅ | ❌ | ❌ |
| 推荐使用 | ⭐推荐 | 仅后端 | 仅前端 |

---

## 🎯 最佳实践

### 1. 日常开发流程

```bash
# 早上启动
./sh/manage.sh start

# 工作中查看状态
./sh/manage.sh status

# 遇到问题看日志
./sh/manage.sh logs 100 backend

# 晚上下班停止
./sh/manage.sh stop
```

### 2. 部署流程

```bash
# 1. 停止服务
./sh/manage.sh stop

# 2. 拉取最新代码
git pull

# 3. 安装依赖
./sh/manage.sh install frontend

# 4. 构建前端
./sh/manage.sh build frontend

# 5. 启动服务
./sh/manage.sh start

# 6. 验证服务
./sh/manage.sh status all
```

### 3. 故障恢复

```bash
# 1. 检查状态
./sh/manage.sh status all

# 2. 查看日志定位问题
./sh/manage.sh logs 200 backend

# 3. 重启服务
./sh/manage.sh restart

# 4. 再次检查
./sh/manage.sh status all
```

---

## 📞 技术支持

如有问题，请查看：
- 后端日志: `~/dev/app/logs/trading.log`
- 前端日志: `~/dev/app/logs/agiquant-web.log`
- PID文件: `~/dev/app/run/*.pid`

---

**维护者**: AgiQuant Team  
**最后更新**: 2026-06-23
