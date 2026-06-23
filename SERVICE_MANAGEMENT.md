# AgiQuant 服务管理完整指南

**最后更新**: 2026-06-23  
**版本**: v5.2.0

## 📋 目录

1. [服务启动方式](#服务启动方式)
2. [前端服务管理](#前端服务管理)
3. [后端服务管理](#后端服务管理)
4. [服务监控](#服务监控)
5. [日志管理](#日志管理)
6. [故障排查](#故障排查)

---

## 🚀 服务启动方式

AgiQuant系统包含两个独立的服务：

### 1. 后端服务 (FastAPI)
- **端口**: 8000
- **管理脚本**: `sh/agiquant.sh`
- **日志位置**: `~/dev/app/logs/trading.log`
- **PID文件**: `~/dev/app/run/agiquant.pid`

### 2. 前端服务 (Vue 3 + Vite)
- **端口**: 3000
- **项目位置**: `src/web/`
- **启动命令**: `npm run dev`

---

## 🎨 前端服务管理

### 启动前端服务

```bash
cd /home/liebin/dev/git/agiquant/src/web
npm run dev
```

**输出示例**:
```
VITE v5.4.21  ready in 424 ms

➜  Local:   http://localhost:3000/
➜  Network: http://192.168.189.191:3000/
➜  press h + enter to show help
```

### 停止前端服务
在终端中按 `Ctrl+C`

### 前端服务特点
- ✅ 热更新（HMR）自动生效代码修改
- ✅ 开发模式下自动代理API请求到后端
- ✅ 支持局域网访问（移动端测试）

---

## 🔧 后端服务管理

### 使用官方脚本管理

#### 1. 启动服务
```bash
/home/liebin/dev/git/agiquant/sh/agiquant.sh start
```

**功能**:
- 自动检查Python环境
- 自动检查依赖（uvicorn, fastapi等）
- 自动初始化数据库表
- 后台运行服务
- 记录PID和日志

#### 2. 停止服务
```bash
/home/liebin/dev/git/agiquant/sh/agiquant.sh stop
```

**功能**:
- 优雅关闭服务
- 等待30秒后强制终止
- 清理PID文件

#### 3. 重启服务
```bash
/home/liebin/dev/git/agiquant/sh/agiquant.sh restart
```

**功能**:
- 先停止再启动
- 适用于配置修改后

#### 4. 查看状态
```bash
/home/liebin/dev/git/agiquant/sh/agiquant.sh status
```

**输出示例**:
```
╔═══════════════════════════════════════════════════════════╗
║                   AgiQuant 服务状态                      ║
╠═══════════════════════════════════════════════════════════╣
║  状态:    运行中 ✅
║  PID:     78709
║  端口:    8000
║  运行时间: 0h 5m 30s
║  日志文件: /home/liebin/dev/app/logs/trading.log
╚═══════════════════════════════════════════════════════════╝
```

#### 5. 查看日志

```bash
# 查看最近50行
/home/liebin/dev/git/agiquant/sh/agiquant.sh logs

# 实时跟踪日志
/home/liebin/dev/git/agiquant/sh/agiquant.sh logs -f

# 查看指定行数
/home/liebin/dev/git/agiquant/sh/agiquant.sh logs -n 100
```

#### 6. 查看服务信息
```bash
/home/liebin/dev/git/agiquant/sh/agiquant.sh info
```

**输出示例**:
```
╔═══════════════════════════════════════════════════════════╗
║                   AgiQuant 服务信息                      ║
╠═══════════════════════════════════════════════════════════╣
║  版本:     5.2.0
║  项目根目录: /home/liebin/dev/git/agiquant
║  日志目录:   /home/liebin/dev/app/logs
║  PID 文件:   /home/liebin/dev/app/run/agiquant.pid
║  监听地址:   0.0.0.0:8000
╚═══════════════════════════════════════════════════════════╝
```

### 手动启动方式（开发调试用）

```bash
cd /home/liebin/dev/git/agiquant
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

**特点**:
- ✅ 代码修改自动重载
- ✅ 前台运行，便于调试
- ❌ 不适合生产环境

---

## 📊 服务监控

### 健康检查

```bash
curl http://localhost:8000/health
```

**正常响应**:
```json
{
    "status": "ok",
    "version": "5.2.0"
}
```

### API文档访问

```bash
# Swagger UI
http://localhost:8000/docs

# ReDoc
http://localhost:8000/redoc

# OpenAPI JSON
http://localhost:8000/openapi.json
```

### 进程监控

```bash
# 查看进程
ps aux | grep uvicorn

# 查看端口占用
lsof -i :8000
netstat -tlnp | grep 8000
```

### 资源监控

```bash
# CPU和内存使用
top -p $(cat ~/dev/app/run/agiquant.pid)

# 磁盘使用
du -sh ~/dev/app/logs/
```

---

## 📝 日志管理

### 日志位置

```
~/dev/app/logs/trading.log
```

### 日志级别

- `DEBUG`: 调试信息
- `INFO`: 一般信息（默认）
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

### 日志内容示例

```
2026-06-23 11:18:01 | INFO     | src.core.storage.database:_setup:122 - 数据库连接成功: sqlite://***
2026-06-23 11:18:02 | INFO     | src.config.futures_config_manager:_load_default_config:89 - 加载默认期货配置: 0 个品种
2026-06-23 11:18:02 | INFO     | src.core.utils.symbol_manager:_load_stock_codes:87 - 加载股票映射: 6097 条
2026-06-23 11:18:02 | INFO     | src.core.utils.symbol_manager:_load_fund_codes:111 - 加载基金映射: 1259 条
INFO:     Started server process [78709]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### 日志轮转

建议定期清理日志文件：

```bash
# 备份并清空日志
cp ~/dev/app/logs/trading.log ~/dev/app/logs/trading.log.bak.$(date +%Y%m%d)
> ~/dev/app/logs/trading.log
```

---

## 🔍 故障排查

### 常见问题及解决方案

#### 1. 服务无法启动

**症状**: 启动脚本报错或无响应

**排查步骤**:
```bash
# 1. 检查端口是否被占用
lsof -i :8000

# 2. 检查Python依赖
python3 -c "import fastapi, uvicorn"

# 3. 查看详细错误日志
tail -100 ~/dev/app/logs/trading.log

# 4. 尝试手动启动
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

**解决方案**:
- 如果端口被占用，停止占用进程或修改端口
- 如果缺少依赖，执行 `pip install -r requirements.txt`
- 根据日志错误信息修复具体问题

#### 2. 前端无法连接后端

**症状**: 前端页面显示API请求失败

**排查步骤**:
```bash
# 1. 确认后端服务运行
/home/liebin/dev/git/agiquant/sh/agiquant.sh status

# 2. 测试API连通性
curl http://localhost:8000/health

# 3. 检查前端代理配置
cat src/web/vite.config.ts

# 4. 检查浏览器控制台错误
```

**解决方案**:
- 确保后端服务正常运行
- 检查前端 `.env.development` 中的 `VITE_API_BASE_URL` 配置
- 清除浏览器缓存

#### 3. 数据库错误

**症状**: 启动时提示数据库错误

**排查步骤**:
```bash
# 1. 检查数据库文件
ls -la data/*.db

# 2. 重新初始化数据库
python3 sh/init_db.py

# 3. 查看数据库日志
grep -i "database\|sqlite" ~/dev/app/logs/trading.log
```

**解决方案**:
- 删除损坏的数据库文件
- 重新运行初始化脚本
- 检查数据库权限

#### 4. 服务异常退出

**症状**: 服务突然停止，PID文件仍存在

**排查步骤**:
```bash
# 1. 清理残留PID文件
rm -f ~/dev/app/run/agiquant.pid

# 2. 查看最后日志
tail -50 ~/dev/app/logs/trading.log

# 3. 检查系统资源
free -h
df -h
```

**解决方案**:
- 清理PID文件后重新启动
- 根据日志定位崩溃原因
- 释放系统资源（内存/磁盘）

#### 5. 前端构建失败

**症状**: `npm run build` 报错

**排查步骤**:
```bash
# 1. 清除缓存
rm -rf node_modules package-lock.json dist

# 2. 重新安装依赖
npm install --registry=https://registry.npmmirror.com

# 3. 查看详细错误
npm run build 2>&1 | tee build-error.log
```

**解决方案**:
- 参考前端项目的 `QUICKSTART.md`
- 检查Node.js版本兼容性
- 查看具体错误信息修复

---

## 🛠️ 常用维护命令

### 日常维护

```bash
# 1. 查看服务状态
/home/liebin/dev/git/agiquant/sh/agiquant.sh status

# 2. 查看实时日志
/home/liebin/dev/git/agiquant/sh/agiquant.sh logs -f

# 3. 重启服务（修改配置后）
/home/liebin/dev/git/agiquant/sh/agiquant.sh restart

# 4. 备份数据
./sh/backup.sh
```

### 开发调试

```bash
# 1. 前端热更新开发
cd src/web && npm run dev

# 2. 后端热重载开发
python3 -m uvicorn src.main:app --reload

# 3. 运行测试
pytest tests/

# 4. 代码检查
flake8 src/
```

### 生产部署

```bash
# 1. 前端生产构建
cd src/web && npm run build

# 2. 部署到Nginx
sudo cp -r dist/* /var/www/agiquant/

# 3. 重启后端服务
/home/liebin/dev/git/agiquant/sh/agiquant.sh restart

# 4. 验证服务
curl http://localhost:8000/health
```

---

## 📞 技术支持

### 相关文档

- [VERIFICATION_REPORT.md](../VERIFICATION_REPORT.md) - 功能验证报告
- [SYSTEM_STATUS.md](../SYSTEM_STATUS.md) - 系统运行状态
- [docs/04-部署运维/](../docs/04-部署运维/) - 部署运维文档
- [docs/04-部署运维/故障排查手册.md](../docs/04-部署运维/故障排查手册.md) - 详细故障排查

### 联系方式

- **邮箱**: lebin_zheng@foxmail.com
- **项目路径**: `/home/liebin/dev/git/agiquant`

### 快速诊断脚本

创建诊断脚本 `diagnose.sh`:

```bash
#!/bin/bash
echo "=== AgiQuant 系统诊断 ==="
echo ""
echo "1. 后端服务状态:"
/home/liebin/dev/git/agiquant/sh/agiquant.sh status
echo ""
echo "2. 后端健康检查:"
curl -s http://localhost:8000/health || echo "❌ 后端无响应"
echo ""
echo "3. 前端服务:"
if curl -s http://localhost:3000 > /dev/null; then
    echo "✅ 前端运行中"
else
    echo "❌ 前端未运行"
fi
echo ""
echo "4. 磁盘空间:"
df -h ~/dev/app/logs/
echo ""
echo "5. 最近错误日志:"
grep -i "error\|exception" ~/dev/app/logs/trading.log | tail -5 || echo "无错误日志"
```

---

**维护者**: AgiQuant Team  
**最后更新**: 2026-06-23
