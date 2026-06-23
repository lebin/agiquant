# AgiQuant Web 架构设计文档

## 🏗️ 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                      用户层 (User Layer)                      │
├─────────────────────────────────────────────────────────────┤
│  PC浏览器  │  移动浏览器  │  平板浏览器  │  PWA应用         │
└─────────────────────────────────────────────────────────────┘
                              ↓ HTTPS / WSS
┌─────────────────────────────────────────────────────────────┐
│                   表现层 (Presentation Layer)                 │
│                    AgiQuant Web Frontend                      │
├─────────────────────────────────────────────────────────────┤
│  Vue 3 SPA  │  Element Plus  │  ECharts  │  KlineCharts    │
│  Pinia      │  Vue Router    │  Axios    │  UnoCSS          │
└─────────────────────────────────────────────────────────────┘
                              ↓ REST API / WebSocket
┌─────────────────────────────────────────────────────────────┐
│                    网关层 (Gateway Layer)                     │
│                        Nginx Reverse Proxy                   │
├─────────────────────────────────────────────────────────────┤
│  静态文件服务  │  API反向代理  │  WebSocket代理  │  SSL终止  │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                   应用层 (Application Layer)                  │
│                     AgiQuant Backend                          │
├─────────────────────────────────────────────────────────────┤
│  FastAPI      │  策略引擎    │  回测引擎    │  风控引擎      │
│  账户管理     │  投资组合    │  报告生成    │  数据分析      │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    数据层 (Data Layer)                        │
├─────────────────────────────────────────────────────────────┤
│  PostgreSQL   │  Redis       │  MinIO/S3   │  TimescaleDB  │
│  (业务数据)   │  (缓存/会话)  │  (文件存储)  │  (时序数据)   │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                 外部服务层 (External Services)                │
├─────────────────────────────────────────────────────────────┤
│  交易所API    │  行情数据源  │  推送服务    │  监控告警      │
└─────────────────────────────────────────────────────────────┘
```

## 📦 前端架构

### 目录结构
```
src/
├── api/                    # API接口层
│   ├── strategy.ts        # 策略管理接口
│   ├── portfolio.ts       # 投资组合接口
│   ├── account.ts         # 账户管理接口
│   └── backtest.ts        # 回测分析接口
│
├── assets/                 # 静态资源
│   ├── images/            # 图片资源
│   └── styles/            # 全局样式
│
├── components/             # 公共组件层
│   ├── Chart/             # 图表组件
│   │   ├── LineChart.vue  # 折线图
│   │   ├── PieChart.vue   # 饼图
│   │   └── KlineChart.vue # K线图
│   ├── Layout/            # 布局组件
│   │   ├── Header.vue     # 头部导航
│   │   ├── Sidebar.vue    # 侧边栏
│   │   └── Footer.vue     # 底部
│   └── Common/            # 通用组件
│       ├── Loading.vue    # 加载组件
│       └── Empty.vue      # 空状态
│
├── views/                  # 页面视图层
│   ├── dashboard/         # 仪表盘
│   │   └── index.vue      # 主页面
│   ├── strategy/          # 策略管理
│   │   └── index.vue      # 列表+表单
│   ├── portfolio/         # 投资组合
│   ├── backtest/          # 回测分析
│   ├── account/           # 账户管理
│   ├── report/            # 报告中心
│   └── system/            # 系统设置
│
├── router/                 # 路由层
│   └── index.ts           # 路由配置
│
├── store/                  # 状态管理层
│   ├── modules/           # 模块化store
│   │   ├── user.ts        # 用户状态
│   │   ├── strategy.ts    # 策略状态
│   │   └── app.ts         # 应用状态
│   └── index.ts           # Store入口
│
├── utils/                  # 工具层
│   ├── request.ts         # HTTP请求封装
│   ├── auth.ts            # 认证工具
│   ├── format.ts          # 格式化工具
│   └── validate.ts        # 验证工具
│
├── types/                  # 类型定义层
│   ├── api.d.ts           # API类型
│   ├── models.d.ts        # 数据模型
│   └── global.d.ts        # 全局类型
│
├── layout/                 # 布局模板
│   └── index.vue          # 主布局
│
├── App.vue                 # 根组件
└── main.ts                 # 应用入口
```

### 数据流架构

```
┌─────────────┐
│   User      │ 用户操作
└──────┬──────┘
       ↓
┌─────────────┐
│   View      │ Vue组件
└──────┬──────┘
       ↓ dispatch
┌─────────────┐
│   Action    │ 业务逻辑
└──────┬──────┘
       ↓ commit
┌─────────────┐
│   Mutation  │ 状态变更
└──────┬──────┘
       ↓ mutate
┌─────────────┐
│   State     │ Pinia Store
└──────┬──────┘
       ↓ react
┌─────────────┐
│   View      │ 视图更新
└─────────────┘
```

### 组件通信

```
Props Down (父→子)
┌──────────┐
│ Parent   │ :prop="value"
└────┬─────┘
     ↓
┌──────────┐
│  Child   │ props: ['prop']
└──────────┘

Events Up (子→父)
┌──────────┐
│  Child   │ emit('event', data)
└────┬─────┘
     ↓
┌──────────┐
│ Parent   │ @event="handler"
└──────────┘

Global State (跨组件)
┌──────────┐     ┌──────────┐
│Component │←──→│  Pinia   │←──→│Component │
└──────────┘     └──────────┘     └──────────┘
```

## 🔌 API对接架构

### REST API调用流程

```
Vue Component
     ↓
API Module (src/api/*.ts)
     ↓
Axios Instance (utils/request.ts)
     ↓
Request Interceptor (添加Token)
     ↓
HTTP Request
     ↓
Nginx Proxy (/api → Backend)
     ↓
FastAPI Backend
     ↓
Response Interceptor (处理错误)
     ↓
Return to Component
```

### WebSocket实时推送

```
Backend (Event Engine)
     ↓ publish
Redis Pub/Sub
     ↓ subscribe
WebSocket Server
     ↓ push
Frontend WebSocket Client
     ↓ update
Pinia Store
     ↓ react
Vue Components (Charts/Tables)
```

## 🎨 UI架构

### 设计系统

```
Design Tokens
├── Colors (色彩系统)
│   ├── Primary: #409EFF
│   ├── Success: #67C23A
│   ├── Warning: #E6A23C
│   └── Danger: #F56C6C
│
├── Typography (字体系统)
│   ├── Font Family
│   ├── Font Size
│   └── Font Weight
│
├── Spacing (间距系统)
│   ├── 4px, 8px, 12px, 16px
│   └── 20px, 24px, 32px
│
└── Shadows (阴影系统)
    ├── Light Shadow
    ├── Medium Shadow
    └── Dark Shadow
```

### 响应式断点

```css
/* Mobile First */
xs: < 768px   (手机)
sm: ≥ 768px   (平板竖屏)
md: ≥ 992px   (平板横屏)
lg: ≥ 1200px  (桌面)
xl: ≥ 1920px  (大屏)
```

## 🔐 安全架构

### 认证流程

```
1. 用户登录
   ↓
2. 提交用户名密码
   ↓
3. Backend验证
   ↓
4. 返回JWT Token
   ↓
5. 前端存储Token (localStorage)
   ↓
6. 后续请求携带Token
   ↓
7. Backend验证Token
   ↓
8. 返回受保护资源
```

### Token刷新机制

```
Access Token (短期，15分钟)
     ↓ 过期
Refresh Token (长期，7天)
     ↓ 换取
New Access Token
```

## 📊 性能优化架构

### 代码分割

```javascript
// vite.config.ts
manualChunks: {
  'element-plus': ['element-plus'],  // UI库
  'echarts': ['echarts'],            // 图表库
  'klinecharts': ['klinecharts'],    // K线库
  'vendor': ['vue', 'vue-router', 'pinia', 'axios']  // 核心库
}
```

### 懒加载策略

```
首屏加载:
- Vue核心
- Router
- Pinia
- Element Plus基础组件

按需加载:
- 路由组件 (动态import)
- ECharts (使用时加载)
- KlineCharts (K线页面加载)
- 大型图标 (按需引入)
```

### 缓存策略

```
浏览器缓存:
- HTML: no-cache
- CSS/JS: 1年 (带hash)
- Images: 1个月

API缓存:
- 静态数据: Redis (1小时)
- 用户会话: Redis (7天)
- 实时数据: 不缓存
```

## 🚀 部署架构

### 开发环境

```
Developer Machine
├── Vite Dev Server (localhost:3000)
│   ├── HMR (热更新)
│   └── Proxy (/api → backend:8000)
│
└── Backend Server (localhost:8000)
    ├── FastAPI
    └── Database
```

### 生产环境

```
Internet
    ↓
┌─────────────┐
│   Nginx     │ (80/443)
│  Load       │
│  Balancer   │
└──────┬──────┘
       ↓
┌─────────────┐
│  Frontend   │ (Static Files)
│  (dist/)    │
└─────────────┘
       ↓
┌─────────────┐
│  Backend    │ (FastAPI)
│  Cluster    │
└──────┬──────┘
       ↓
┌─────────────┐
│  Database   │ (PostgreSQL + Redis)
└─────────────┘
```

### Docker容器化

```dockerfile
Builder Stage:
- Node.js 18
- npm install
- npm run build

Production Stage:
- Nginx Alpine
- Copy dist/
- nginx.conf
- EXPOSE 80
```

## 🔄 状态管理架构

### Pinia Store模块

```typescript
stores/
├── user.ts          # 用户信息、权限
├── app.ts           # 应用配置、主题
├── strategy.ts      # 策略列表、状态
├── portfolio.ts     # 投资组合
├── account.ts       # 账户信息
└── websocket.ts     # WebSocket连接
```

### 持久化策略

```typescript
// 需要持久化的状态
persist: {
  storage: localStorage,
  paths: ['user.token', 'app.theme', 'app.language']
}
```

## 📈 监控架构

### 前端监控

```
Error Tracking:
- Vue Error Handler
- Axios Error Interceptor
- Window Error Event

Performance:
- Navigation Timing
- Resource Timing
- Long Tasks

User Behavior:
- Page View
- Click Event
- API Call
```

### 上报方式

```
同步上报: 关键错误
异步上报: 性能数据
批量上报: 用户行为
```

## 🎯 扩展性设计

### 插件系统

```typescript
// 插件注册
app.use(ElementPlus)
app.use(Pinia)
app.use(Router)
app.use(Unocss)

// 自定义插件
plugins/
├── permission.ts    # 权限指令
├── websocket.ts     # WebSocket插件
└── chart.ts         # 图表插件
```

### 微前端预留

```
主应用 (AgiQuant Web)
├── 仪表盘模块
├── 策略模块
├── 回测模块
└── 可扩展新模块...

每个模块可独立开发、部署
```

---

**架构版本**: v1.0  
**更新时间**: 2026-06-23  
**维护者**: AgiQuant Team
