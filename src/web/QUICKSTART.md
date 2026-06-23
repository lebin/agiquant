# AgiQuant Web 快速开始指南

## 🚀 5分钟快速启动

### 前置要求
- Node.js >= 16.0.0
- npm >= 8.0.0

### 步骤1: 安装依赖
```bash
cd /home/liebin/dev/git/agiquant/src/web
npm install --registry=https://registry.npmmirror.com
```

### 步骤2: 配置后端API
编辑 `.env.development` 文件：
```bash
VITE_API_BASE_URL=http://localhost:8000
```

确保AgiQuant后端服务运行在 8000 端口。

### 步骤3: 启动开发服务器
```bash
npm run dev
```

### 步骤4: 访问应用
打开浏览器访问: http://localhost:3000

## 📦 生产部署

### 方式一: 直接部署

```bash
# 1. 构建
npm run build

# 2. 将dist目录部署到Web服务器
# 3. 配置Nginx（参考nginx.conf.example）
```

### 方式二: Docker部署

```bash
# 1. 构建镜像
docker build -t agiquant-web:latest .

# 2. 运行容器
docker run -d \
  --name agiquant-web \
  -p 80:80 \
  agiquant-web:latest

# 3. 访问 http://your-server-ip
```

## 🔧 常见问题

### Q: 如何修改API地址？
A: 修改 `.env.development` (开发) 或 `.env.production` (生产) 中的 `VITE_API_BASE_URL`

### Q: 如何修改端口？
A: 修改 `vite.config.ts` 中的 `server.port`

### Q: 构建失败怎么办？
A: 删除 `node_modules` 和 `package-lock.json`，重新运行 `npm install`

### Q: 如何查看后端API文档？
A: 访问 http://localhost:8000/docs (FastAPI自动生成的Swagger文档)

## 📚 更多文档

- [README.md](./README.md) - 项目详细介绍
- [DEPLOYMENT.md](./DEPLOYMENT.md) - 完整部署指南
- [PROJECT_SUMMARY.md](./PROJECT_SUMMARY.md) - 项目总结

## 💡 提示

1. 开发时确保后端服务已启动
2. 检查浏览器控制台是否有错误
3. 使用Chrome DevTools调试网络请求
4. 移动端访问请使用现代浏览器

## 🆘 需要帮助？

Email: lebin_zheng@foxmail.com
