# AgiQuant Web 部署指南

## 目录
- [开发环境](#开发环境)
- [生产环境](#生产环境)
- [Docker部署](#docker部署)
- [Nginx配置](#nginx配置)
- [环境变量](#环境变量)

## 开发环境

### 1. 安装依赖
```bash
npm install --registry=https://registry.npmmirror.com
```

### 2. 启动开发服务器
```bash
npm run dev
```

访问 http://localhost:3000

### 3. 配置API代理
开发环境下，Vite会自动将 `/api` 请求代理到后端服务。
修改 `.env.development` 文件中的 `VITE_API_BASE_URL` 为后端API地址。

## 生产环境

### 1. 构建
```bash
npm run build
```

构建产物位于 `dist` 目录。

### 2. 部署到服务器

#### 方式一：直接部署

将 `dist` 目录上传到服务器，使用Nginx提供服务。

```bash
# 上传dist目录到服务器
scp -r dist/* user@server:/var/www/agiquant-web/

# 在服务器上配置Nginx（见下方Nginx配置部分）
```

#### 方式二：使用PM2（推荐Node.js环境）

创建 `ecosystem.config.js`:
```javascript
module.exports = {
  apps: [{
    name: 'agiquant-web',
    script: 'serve',
    env: {
      PM2_SERVE_PATH: './dist',
      PM2_SERVE_PORT: 3000
    }
  }]
}
```

启动：
```bash
pm2 start ecosystem.config.js
```

## Docker部署

### 1. 构建镜像
```bash
docker build -t agiquant-web:latest .
```

### 2. 运行容器
```bash
docker run -d \
  --name agiquant-web \
  -p 80:80 \
  -p 443:443 \
  agiquant-web:latest
```

### 3. 使用Docker Compose

创建 `docker-compose.yml`:
```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "80:80"
      - "443:443"
    restart: unless-stopped
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
    
  backend:
    image: agiquant-backend:latest
    ports:
      - "8000:8000"
    restart: unless-stopped
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/agiquant
    depends_on:
      - db
  
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: agiquant
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

启动：
```bash
docker-compose up -d
```

## Nginx配置

详见 `nginx.conf.example` 文件。

关键配置点：
1. **SPA路由支持**：使用 `try_files $uri $uri/ /index.html;`
2. **API代理**：将 `/api/` 代理到后端服务
3. **WebSocket支持**：如果需要实时数据推送
4. **静态资源缓存**：设置长期缓存
5. **HTTPS**：生产环境强烈建议使用HTTPS

### 基本配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    root /path/to/dist;
    index index.html;
    
    # SPA路由支持
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # API代理
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 环境变量

### 开发环境 (.env.development)
```bash
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_TITLE=AgiQuant 量化交易管理后台
VITE_APP_VERSION=1.0.0
```

### 生产环境 (.env.production)
```bash
VITE_API_BASE_URL=/api
VITE_APP_TITLE=AgiQuant 量化交易管理后台
VITE_APP_VERSION=1.0.0
```

## 性能优化建议

1. **启用Gzip压缩**
   - Nginx配置中已包含gzip配置

2. **使用CDN**
   - 将静态资源托管到CDN
   - 修改vite.config.ts中的base配置

3. **代码分割**
   - 已在vite.config.ts中配置manualChunks

4. **懒加载路由**
   - 所有路由组件都已使用动态导入

5. **图片优化**
   - 使用WebP格式
   - 添加图片懒加载

## 监控和日志

### 前端错误监控
建议集成以下服务之一：
- Sentry
- Fundebug
- 阿里云ARMS

### Nginx日志
```bash
# 访问日志
tail -f /var/log/nginx/access.log

# 错误日志
tail -f /var/log/nginx/error.log
```

## 安全建议

1. **启用HTTPS**
   - 使用Let's Encrypt免费证书
   - 配置SSL/TLS

2. **CORS配置**
   - 在后端配置允许的域名

3. **安全头**
   - X-Frame-Options
   - X-Content-Type-Options
   - Content-Security-Policy

4. **速率限制**
   - 在Nginx中配置请求频率限制

## 故障排查

### 白屏问题
1. 检查浏览器控制台错误
2. 确认API地址配置正确
3. 检查后端服务是否正常运行

### 路由404
1. 确认Nginx配置了SPA支持
2. 检查路由配置是否正确

### API请求失败
1. 检查API地址配置
2. 确认后端服务运行正常
3. 检查CORS配置

## 更新部署

```bash
# 1. 拉取最新代码
git pull

# 2. 安装依赖（如有变化）
npm install

# 3. 构建
npm run build

# 4. 重启服务
# Nginx: sudo systemctl reload nginx
# Docker: docker-compose restart
# PM2: pm2 restart agiquant-web
```

## 备份和恢复

### 备份
```bash
# 备份配置文件
tar -czf backup.tar.gz dist/ nginx.conf .env*
```

### 恢复
```bash
tar -xzf backup.tar.gz
```

## 联系支持

如有问题，请联系：
- Email: lebin_zheng@foxmail.com
- 项目地址: /home/liebin/dev/git/agiquant
