# 🚀 AgiQuant 系统运行状态

**最后更新**: 2026-06-23 11:12  
**状态**: ✅ 正常运行

## 📊 服务状态

### ✅ 后端服务 (FastAPI)
```
地址: http://localhost:8000
状态: 运行中
版本: v5.2.0
进程: 74061 (reloader) / 74191 (server)
数据库: SQLite ✅ 已连接
```

### ✅ 前端服务 (Vue 3 + Vite)
```
地址: http://localhost:3000
网络: http://192.168.189.191:3000
状态: 运行中
热更新: 已启用
```

## 🌐 快速访问

| 服务 | 地址 | 说明 |
|------|------|------|
| 🎨 前端应用 | http://localhost:3000 | 量化交易管理后台 |
| 📚 API文档 | http://localhost:8000/docs | Swagger UI |
| 🔍 健康检查 | http://localhost:8000/health | 系统状态 |
| 📊 OpenAPI | http://localhost:8000/openapi.json | API定义 |

## ✅ 已验证功能

### 核心功能
- [x] 仪表盘页面
- [x] 策略管理页面
- [x] 投资组合页面
- [x] 回测分析页面
- [x] 账户管理页面
- [x] 报告中心（框架）
- [x] 系统设置（框架）

### API接口
- [x] 健康检查 `/health`
- [x] 投资组合摘要 `/api/v1/v1/portfolio/summary`
- [x] 策略列表 `/api/v1/v1/strategy/list`
- [x] 配置管理 `/api/v1/v1/config/sources`

### 图表功能
- [x] ECharts收益曲线
- [x] ECharts资产配置饼图
- [x] KlineCharts K线图

## ⚠️ 已知问题

1. **API路径重复**: `/api/v1/v1/*` 应为 `/api/v1/*`
2. **部分API未实现**: 账户、回测等接口待开发
3. **策略配置缺失**: 需创建 `strategies.yaml`
4. **期货配置为空**: 需添加品种配置

## 🔧 常用命令

### 查看服务状态
```bash
# 后端日志
tail -f /tmp/agiquant-backend.log

# 前端日志  
tail -f /tmp/agiquant-frontend.log
```

### 重启服务
```bash
# 停止服务 (Ctrl+C)
# 重新启动
cd /home/liebin/dev/git/agiquant
python3 -m uvicorn src.main:app --reload  # 后端

cd /home/liebin/dev/git/agiquant/src/web
npm run dev  # 前端
```

### 测试API
```bash
./test_api.sh
```

## 📱 移动端访问

在手机浏览器中访问:
```
http://192.168.189.191:3000
```

确保手机和电脑在同一局域网内。

## 📖 相关文档

- [VERIFICATION_REPORT.md](./VERIFICATION_REPORT.md) - 详细验证报告
- [src/web/README.md](./src/web/README.md) - 前端项目说明
- [src/web/QUICKSTART.md](./src/web/QUICKSTART.md) - 快速开始
- [src/web/DEPLOYMENT.md](./src/web/DEPLOYMENT.md) - 部署指南

## 💡 提示

1. 首次访问建议先查看API文档了解可用接口
2. 前端页面会显示模拟数据，真实数据需要后端支持
3. 开发环境下修改代码会自动热更新
4. 遇到问题请查看详细验证报告

---

**维护者**: AgiQuant Team  
**联系方式**: lebin_zheng@foxmail.com
