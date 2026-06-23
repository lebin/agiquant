# AgiQuant Web - 量化交易管理后台

基于 Vue 3 + TypeScript + Vite 构建的现代化量化交易管理后台前端系统。

## 技术栈

- **框架**: Vue 3.4 + TypeScript 5.3
- **构建工具**: Vite 5.0
- **UI组件库**: Element Plus 2.5
- **状态管理**: Pinia 2.1
- **路由**: Vue Router 4.2
- **HTTP客户端**: Axios 1.6
- **图表库**: ECharts 5.4 + KlineCharts 9.8
- **CSS方案**: UnoCSS + SCSS
- **代码规范**: ESLint + Prettier

## 功能特性

### 核心功能
- ✅ 仪表盘 - 实时数据监控、收益曲线、资产配置、K线图
- ✅ 策略管理 - 策略创建、启动/停止、回测、性能分析
- ✅ 投资组合 - 组合管理、资产配置、收益分析
- ✅ 回测分析 - 历史回测、结果对比、性能评估
- ✅ 账户管理 - 多账户管理、资金监控
- ✅ 报告中心 - 交易报告、绩效报告（开发中）
- ✅ 系统设置 - 系统配置（开发中）

### 技术特性
- 📱 响应式设计，支持PC端和移动端
- 🎨 优雅的UI设计，现代化的交互体验
- 📊 专业的K线图和金融图表
- 🔐 JWT认证支持
- 🚀 自动导入，提升开发效率
- 📦 代码分割，优化加载性能

## 快速开始

### 环境要求

- Node.js >= 16.0.0
- npm >= 8.0.0

### 安装依赖

```bash
npm install --registry=https://registry.npmmirror.com
```

### 开发模式

```bash
npm run dev
```

访问 http://localhost:3000

### 生产构建

```bash
npm run build
```

构建产物位于 `dist` 目录

### 预览构建结果

```bash
npm run preview
```

## 项目结构

```
src/
├── api/              # API接口定义
│   ├── strategy.ts   # 策略管理API
│   ├── portfolio.ts  # 投资组合API
│   ├── account.ts    # 账户管理API
│   └── backtest.ts   # 回测API
├── assets/           # 静态资源
│   ├── images/       # 图片资源
│   └── styles/       # 样式文件
├── components/       # 公共组件
│   ├── Chart/        # 图表组件
│   ├── Layout/       # 布局组件
│   └── Common/       # 通用组件
├── views/            # 页面视图
│   ├── dashboard/    # 仪表盘
│   ├── strategy/     # 策略管理
│   ├── portfolio/    # 投资组合
│   ├── backtest/     # 回测分析
│   ├── account/      # 账户管理
│   ├── report/       # 报告中心
│   └── system/       # 系统设置
├── router/           # 路由配置
├── store/            # 状态管理
├── utils/            # 工具函数
│   └── request.ts    # HTTP请求封装
└── types/            # TypeScript类型定义
```

## API对接

前端通过 `/api/v1` 前缀与后端AgiQuant API进行通信。

后端接口文档请参考AgiQuant项目的API文档。

## 开发规范

- 使用 TypeScript 严格模式
- 组件采用 Composition API
- 遵循 Vue 3 最佳实践
- 使用 ESLint 进行代码检查

## 浏览器支持

- Chrome >= 87
- Firefox >= 78
- Safari >= 14
- Edge >= 88

## License

AGPL-3.0-or-later

## 作者

Zheng Lie Bin <lebin_zheng@foxmail.com>
