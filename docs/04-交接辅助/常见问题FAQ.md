# AgiQuant 常见问题 FAQ

**适用对象**: 所有开发人员  
**更新时间**: 2026-06-23  
**版本**: v1.0

---

## 📋 目录

### [环境搭建](#环境搭建)
### [服务管理](#服务管理)
### [前端开发](#前端开发)
### [后端开发](#后端开发)
### [数据库问题](#数据库问题)
### [API调用](#api调用)
### [性能优化](#性能优化)
### [部署运维](#部署运维)

---

## 环境搭建

### Q1: Python版本要求是多少？

**A**: 需要Python 3.10或更高版本。

```bash
# 检查Python版本
python3 --version

# 如果版本过低，升级
sudo apt update
sudo apt install python3.10
```

### Q2: Node.js版本有要求吗？

**A**: 推荐Node.js 16 LTS或更高版本。

```bash
# 检查Node.js版本
node --version
npm --version

# 推荐使用nvm管理Node版本
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
nvm install 16
nvm use 16
```

### Q3: 如何快速安装所有依赖？

**A**: 使用自动化安装脚本。

```bash
./sh/manage.sh install
```

这会同时安装Python和Node.js的所有依赖。

### Q4: 虚拟环境必须使用吗？

**A**: 强烈推荐使用虚拟环境，避免依赖冲突。

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/macOS

# 退出虚拟环境
deactivate
```

---

## 服务管理

### Q5: 如何启动所有服务？

**A**: 使用统一管理脚本。

```bash
# 启动所有服务
./sh/manage.sh start

# 分别启动
./sh/manage.sh start backend   # 仅后端
./sh/web.sh start              # 仅前端
```

### Q6: 服务启动失败怎么办？

**A**: 按以下步骤排查：

```bash
# 1. 查看日志
./sh/manage.sh logs

# 2. 检查端口占用
lsof -i :8000  # 后端端口
lsof -i :3000  # 前端端口

# 3. 杀死占用进程
kill -9 <PID>

# 4. 重新启动
./sh/manage.sh restart
```

### Q7: 如何查看实时日志？

**A**: 使用`-f`参数跟踪日志。

```bash
# 后端日志
./sh/manage.sh logs -f

# 前端日志
tail -f ~/dev/app/logs/agiquant-web.log

# 系统日志
tail -f ~/dev/app/logs/trading.log
```

### Q8: PID文件是什么？为什么重要？

**A**: PID文件存储进程ID，用于管理服务。

```bash
# PID文件位置
~/dev/app/run/agiquant.pid

# 如果PID文件损坏，手动清理
rm ~/dev/app/run/agiquant.pid
./sh/manage.sh start
```

---

## 前端开发

### Q9: 前端页面白屏怎么办？

**A**: 可能原因及解决方案：

1. **后端未启动**
   ```bash
   ./sh/manage.sh status
   ./sh/manage.sh start backend
   ```

2. **API代理配置错误**
   - 检查 `src/web/vite.config.ts` 中的proxy配置
   - 确保后端运行在8000端口

3. **浏览器缓存**
   - 硬刷新：Ctrl+F5 (Windows) / Cmd+Shift+R (Mac)
   - 清除缓存：Ctrl+Shift+Delete

4. **构建错误**
   ```bash
   cd src/web
   npm run build
   ```

### Q10: 如何添加新页面？

**A**: 按以下步骤操作：

1. **创建Vue组件**
   ```vue
   <!-- src/views/example/index.vue -->
   <template>
     <div>示例页面</div>
   </template>
   
   <script setup lang="ts">
   // 组件逻辑
   </script>
   ```

2. **添加路由**
   ```typescript
   // src/router/index.ts
   {
     path: '/example',
     name: 'Example',
     component: () => import('@/views/example/index.vue'),
     meta: { title: '示例页面', icon: 'Document' }
   }
   ```

3. **添加到菜单**（如需要）
   - 在layout组件的侧边栏菜单中添加

### Q11: TypeScript类型错误如何处理？

**A**: 

```bash
# 1. 检查类型定义
cd src/web
npm run type-check

# 2. 重新生成类型
rm -rf node_modules/.vite
npm run dev

# 3. 更新依赖
npm update
```

### Q12: 如何调试前端代码？

**A**: 

**方法1: Chrome DevTools**
1. 打开Chrome开发者工具（F12）
2. 切换到Sources标签
3. 设置断点调试

**方法2: VSCode调试**
1. 安装"Debugger for Chrome"扩展
2. 配置launch.json
3. 按F5启动调试

**方法3: console.log**
```typescript
console.log('变量值:', variable)
console.table(arrayData)  // 表格形式显示数组
```

---

## 后端开发

### Q13: FastAPI如何添加新接口？

**A**: 

1. **创建API文件**
   ```python
   # src/api/example_api.py
   from fastapi import APIRouter
   
   router = APIRouter()
   
   @router.get("/example", summary="示例接口")
   async def get_example():
       return {"message": "Hello"}
   ```

2. **注册路由**
   ```python
   # src/api/v1_api.py
   from .example_api import router as example_router
   
   router.include_router(example_router, prefix="/example", tags=["示例"])
   ```

3. **测试接口**
   - 访问 http://localhost:8000/docs
   - 或使用curl测试

### Q14: 如何调试后端代码？

**A**: 

**方法1: 日志输出**
```python
from src.core.utils.logger import logger

logger.info("信息日志")
logger.error("错误日志")
logger.debug(f"变量值: {variable}")
```

**方法2: VSCode调试**
1. 配置launch.json（见开发环境搭建指南）
2. 设置断点
3. 按F5启动调试

**方法3: Postman测试**
- 导入OpenAPI规范：http://localhost:8000/openapi.json

### Q15: SQLAlchemy查询很慢怎么办？

**A**: 

1. **添加索引**
   ```python
   # 在模型定义中添加
   __table_args__ = (
       Index('idx_column_name', 'column_name'),
   )
   ```

2. **使用懒加载**
   ```python
   # 避免N+1查询问题
   session.query(User).options(joinedload(User.orders)).all()
   ```

3. **分页查询**
   ```python
   # 不要一次性加载所有数据
   query.offset(offset).limit(limit).all()
   ```

4. **查看执行计划**
   ```python
   from sqlalchemy import text
   result = session.execute(text("EXPLAIN QUERY PLAN SELECT ..."))
   ```

### Q16: 如何处理异步任务？

**A**: 使用Celery或BackgroundTasks。

**简单任务**（FastAPI内置）:
```python
from fastapi import BackgroundTasks

async def send_email(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_notification, email)
    return {"message": "Email will be sent"}
```

**复杂任务**（Celery）:
```python
# 需要额外安装celery和redis
from celery import Celery

app = Celery('tasks', broker='redis://localhost:6379')

@app.task
def long_running_task():
    # 耗时操作
    pass
```

---

## 数据库问题

### Q17: 数据库文件在哪里？

**A**: 
```bash
# SQLite数据库位置
~/dev/app/data/agiquant.db

# 查看数据库大小
ls -lh ~/dev/app/data/agiquant.db

# 备份数据库
cp ~/dev/app/data/agiquant.db ~/dev/app/data/agiquant.db.backup
```

### Q18: 如何查看数据库表结构？

**A**: 

**方法1: 使用sqlite3命令行**
```bash
sqlite3 ~/dev/app/data/agiquant.db

# 查看所有表
.tables

# 查看表结构
.schema strategy_instances

# 查询数据
SELECT * FROM strategy_instances LIMIT 5;
```

**方法2: 使用DB Browser for SQLite**
- 图形化工具，更直观
- 下载地址: https://sqlitebrowser.org/

### Q19: 数据库迁移怎么做？

**A**: 

**方式1: Alembic（推荐）**
```bash
# 安装Alembic
pip install alembic

# 初始化
alembic init alembic

# 创建迁移
alembic revision --autogenerate -m "Add new table"

# 应用迁移
alembic upgrade head
```

**方式2: 手动SQL**
```python
# 在database.py的create_tables方法中添加
cursor.execute("""
    ALTER TABLE orders ADD COLUMN new_column VARCHAR(100);
""")
```

### Q20: 如何切换到PostgreSQL？

**A**: 

1. **安装PostgreSQL驱动**
   ```bash
   pip install psycopg2-binary
   ```

2. **修改数据库URL**
   ```python
   # src/core/storage/database.py
   DATABASE_URL = "postgresql://user:password@localhost:5432/agiquant"
   ```

3. **创建数据库**
   ```bash
   createdb agiquant
   ```

4. **运行迁移**
   ```bash
   ./sh/manage.sh restart backend
   ```

---

## API调用

### Q21: 如何获取API Token？

**A**: 

```bash
# 登录获取Token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 响应包含token
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### Q22: 如何在请求中携带Token？

**A**: 

**curl方式**:
```bash
curl http://localhost:8000/api/v1/strategy/instances \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**JavaScript方式**:
```typescript
import request from '@/utils/request'

// request.ts已自动处理Token
const response = await request({
  url: '/api/v1/strategy/instances',
  method: 'get'
})
```

### Q23: API返回401 Unauthorized怎么办？

**A**: 

1. **Token过期**
   ```bash
   # 重新登录获取新Token
   curl -X POST http://localhost:8000/api/v1/auth/login ...
   ```

2. **Token格式错误**
   - 确保Header格式正确：`Authorization: Bearer <token>`
   - 注意Bearer后面有空格

3. **Token被篡改**
   - 重新复制完整的Token字符串

### Q24: 如何测试WebSocket连接？

**A**: 

**使用wscat工具**:
```bash
# 安装wscat
npm install -g wscat

# 连接WebSocket
wscat -c ws://localhost:8000/ws/market/SHFE.rb2401
```

**使用JavaScript**:
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/market/SHFE.rb2401');

ws.onmessage = (event) => {
  console.log('收到消息:', JSON.parse(event.data));
};

ws.onerror = (error) => {
  console.error('WebSocket错误:', error);
};
```

---

## 性能优化

### Q25: 前端加载很慢怎么办？

**A**: 

1. **启用gzip压缩**
   ```nginx
   # nginx.conf
   gzip on;
   gzip_types text/plain application/javascript;
   ```

2. **代码分割**
   ```typescript
   // 路由懒加载（已实现）
   component: () => import('@/views/example/index.vue')
   ```

3. **减少打包体积**
   ```bash
   # 分析打包体积
   npm run build -- --report
   
   # 移除未使用的依赖
   npm prune
   ```

4. **启用CDN**
   - 将静态资源上传到CDN
   - 修改vite.config.ts中的base路径

### Q26: 后端响应慢如何优化？

**A**: 

1. **数据库优化**
   - 添加索引（见Q15）
   - 使用连接池
   - 缓存热点数据

2. **异步处理**
   - 耗时操作放入后台任务
   - 使用消息队列

3. **限流保护**
   ```python
   from slowapi import Limiter
   
   limiter = Limiter(key_func=get_remote_address)
   
   @router.get("/data")
   @limiter.limit("10/minute")  # 每分钟10次
   async def get_data(request: Request):
       return {"data": "..."}
   ```

4. **监控性能**
   ```python
   import time
   
   start = time.time()
   # 业务逻辑
   duration = time.time() - start
   logger.info(f"接口耗时: {duration:.3f}s")
   ```

---

## 部署运维

### Q27: 如何部署到生产环境？

**A**: 详见[生产环境部署.md](../04-部署运维/生产环境部署.md)

简要步骤：
```bash
# 1. 构建前端
cd src/web
npm run build

# 2. 配置Nginx
# 参考 src/web/nginx.conf.example

# 3. 启动后端（使用gunicorn）
gunicorn src.main:app -k uvicorn.workers.UvicornWorker -w 4 -b 0.0.0.0:8000

# 4. 配置HTTPS
# 使用Let's Encrypt免费证书
```

### Q28: 如何实现零停机部署？

**A**: 使用蓝绿部署策略。

```bash
# 1. 启动新版本（不同端口）
uvicorn src.main:app --port 8001 &

# 2. 健康检查
curl http://localhost:8001/health

# 3. 切换Nginx upstream
# 修改nginx配置，将流量指向8001

# 4. 重载Nginx
nginx -s reload

# 5. 停止旧版本
kill <old_pid>
```

### Q29: 如何监控系统状态？

**A**: 

**方式1: Prometheus + Grafana**
```bash
# 安装prometheus客户端
pip install prometheus-client

# 添加指标暴露端点
from prometheus_client import generate_latest

@router.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

**方式2: 自定义监控脚本**
```bash
#!/bin/bash
# monitor.sh

# 检查服务状态
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo "后端服务异常" | mail -s "告警" admin@example.com
fi

# 检查磁盘空间
df -h | awk '$5 > 90% {print "磁盘空间不足: " $0}'
```

### Q30: 日志文件太大怎么办？

**A**: 

**方式1: 日志轮转**
```bash
# 使用logrotate
cat > /etc/logrotate.d/agiquant << EOF
/home/liebin/dev/app/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
EOF
```

**方式2: 定期清理**
```bash
# crontab定时任务
0 2 * * * find ~/dev/app/logs -name "*.log" -mtime +7 -delete
```

**方式3: 调整日志级别**
```python
# 生产环境只记录WARNING以上级别
logger.setLevel(logging.WARNING)
```

---

## 其他问题

### Q31: 如何贡献代码？

**A**: 

1. Fork项目到自己的GitHub
2. 创建功能分支：`git checkout -b feature/xxx`
3. 提交代码：`git commit -am 'feat: add xxx'`
4. 推送到远程：`git push origin feature/xxx`
5. 创建Pull Request

### Q32: 遇到bug如何报告？

**A**: 

1. **提供详细信息**
   - 操作系统版本
   - Python/Node.js版本
   - 错误日志
   - 复现步骤

2. **截图或录屏**
   - 前端问题提供截图
   - 交互问题提供录屏

3. **提交Issue**
   - GitHub Issues页面
   - 使用bug模板

### Q33: 如何联系开发团队？

**A**: 详见[联系人清单.md](./联系人清单.md)

- **技术支持**: tech-support@agiquant.com
- **项目管理者**: pm@agiquant.com
- **紧急联系**: 电话/企业微信

### Q34: 文档有误如何反馈？

**A**: 

1. 直接编辑Markdown文件
2. 提交Pull Request
3. 或在Issue中说明

---

## 📚 相关资源

- [开发环境搭建指南.md](./开发环境搭建指南.md)
- [服务管理脚本.md](../04-部署运维/服务管理脚本.md)
- [API文档.md](../05-API文档/API文档.md)
- [代码规范.md](./代码规范.md)
- [Git工作流.md](./Git工作流.md)

---

**维护者**: AgiQuant Team  
**最后更新**: 2026-06-23  
**反馈渠道**: 提交Issue或联系技术团队
