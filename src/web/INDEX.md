# 📚 AgiQuant Web 文档索引

欢迎使用 AgiQuant Web - 现代化量化交易管理后台！

## 📖 快速导航

### 🚀 新手入门
- **[QUICKSTART.md](./QUICKSTART.md)** - 5分钟快速启动指南
  - 安装依赖
  - 配置环境
  - 启动开发服务器
  - 常见问题解答

### 📘 项目介绍
- **[README.md](./README.md)** - 项目概述和基础说明
  - 技术栈介绍
  - 功能特性列表
  - 项目结构说明
  - 快速开始指南

### 🏗️ 技术架构
- **[ARCHITECTURE.md](./ARCHITECTURE.md)** - 详细架构设计文档
  - 整体架构图
  - 前端架构设计
  - API对接流程
  - 安全架构
  - 性能优化策略
  - 部署架构

### 📊 功能对比
- **[COMPARISON.md](./COMPARISON.md)** - vnpy vs AgiQuant Web
  - 功能对比表
  - UI/UX对比
  - 移动端支持对比
  - 适用场景分析
  - 迁移建议

### 🚢 部署指南
- **[DEPLOYMENT.md](./DEPLOYMENT.md)** - 完整部署文档
  - 开发环境配置
  - 生产环境部署
  - Docker容器化部署
  - Nginx配置详解
  - 环境变量说明
  - 性能优化建议
  - 故障排查指南

### 📝 项目总结
- **[PROJECT_SUMMARY.md](./PROJECT_SUMMARY.md)** - 项目完成总结
  - 完成情况清单
  - 技术指标
  - UI/UX特性
  - 特色亮点
  - 后续优化建议

## 🎯 根据角色选择文档

### 👨‍💻 开发者
1. 先看 [QUICKSTART.md](./QUICKSTART.md) 快速上手
2. 再看 [README.md](./README.md) 了解项目
3. 深入 [ARCHITECTURE.md](./ARCHITECTURE.md) 理解架构
4. 参考 [COMPARISON.md](./COMPARISON.md) 了解优势

### 🚀 运维人员
1. 直接看 [DEPLOYMENT.md](./DEPLOYMENT.md) 部署指南
2. 查看 [ARCHITECTURE.md](./ARCHITECTURE.md) 了解架构
3. 参考 Dockerfile 和 nginx.conf.example

### 👔 项目经理
1. 阅读 [PROJECT_SUMMARY.md](./PROJECT_SUMMARY.md) 了解全貌
2. 查看 [COMPARISON.md](./COMPARISON.md) 了解竞争优势
3. 浏览 [README.md](./README.md) 了解功能

### 🔍 技术评估者
1. 全面阅读所有文档
2. 重点关注 [ARCHITECTURE.md](./ARCHITECTURE.md)
3. 对比 [COMPARISON.md](./COMPARISON.md)
4. 审查代码质量

## 📂 配置文件说明

### 开发配置
- **package.json** - 项目依赖和脚本
- **vite.config.ts** - Vite构建配置
- **tsconfig.json** - TypeScript配置
- **unocss.config.ts** - UnoCSS配置
- **.env.development** - 开发环境变量

### 生产配置
- **.env.production** - 生产环境变量
- **Dockerfile** - Docker构建配置
- **nginx.conf.example** - Nginx配置示例
- **.dockerignore** - Docker忽略文件

### 工具脚本
- **start.sh** - 开发环境启动脚本

## 🎓 学习路径

### 第1天：环境搭建
```
✅ 安装Node.js
✅ 克隆项目
✅ 安装依赖
✅ 启动开发服务器
✅ 访问 http://localhost:3000
```

### 第2天：了解架构
```
✅ 阅读 README.md
✅ 浏览项目结构
✅ 理解数据流
✅ 查看API接口
```

### 第3天：功能开发
```
✅ 创建新页面
✅ 添加API接口
✅ 集成图表组件
✅ 实现业务逻辑
```

### 第4天：部署上线
```
✅ 生产构建
✅ 配置Nginx
✅ Docker部署
✅ 域名绑定
✅ HTTPS配置
```

## 🔧 常用命令速查

### 开发阶段
```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 代码检查
npm run lint
```

### 构建阶段
```bash
# 生产构建
npm run build

# 类型检查 + 构建
npm run build:check

# 预览构建结果
npm run preview
```

### 部署阶段
```bash
# Docker构建
docker build -t agiquant-web .

# Docker运行
docker run -d -p 80:80 agiquant-web

# Docker Compose
docker-compose up -d
```

## 🆘 获取帮助

### 问题排查顺序
1. 查看浏览器控制台错误
2. 检查网络请求状态
3. 确认后端服务运行
4. 查看相关文档
5. 搜索Issues

### 联系方式
- 📧 Email: lebin_zheng@foxmail.com
- 📍 项目路径: /home/liebin/dev/git/agiquant/src/web

### 文档更新
如发现文档错误或需要补充，请：
1. 提交Issue描述问题
2. 或直接提交PR修复

## 📊 文档统计

| 文档 | 大小 | 用途 | 目标读者 |
|------|------|------|----------|
| QUICKSTART.md | 1.8KB | 快速启动 | 所有人 |
| README.md | 3.1KB | 项目介绍 | 所有人 |
| ARCHITECTURE.md | 15KB | 架构设计 | 开发者 |
| COMPARISON.md | 6.8KB | 功能对比 | 评估者 |
| DEPLOYMENT.md | 5.0KB | 部署指南 | 运维人员 |
| PROJECT_SUMMARY.md | 7.5KB | 项目总结 | 管理者 |

**总计**: 6个文档，约39KB

## 🎯 下一步行动

### 立即开始
```bash
cd /home/liebin/dev/git/agiquant/src/web
npm install
npm run dev
```

### 深入学习
1. 阅读 Vue 3 官方文档
2. 学习 Element Plus 组件库
3. 研究 ECharts 图表配置
4. 掌握 KlineCharts 用法

### 贡献代码
1. Fork 项目
2. 创建特性分支
3. 提交改动
4. 发起 Pull Request

---

**最后更新**: 2026-06-23  
**文档版本**: v1.0  
**维护团队**: AgiQuant Team

---

## 🌟 如果喜欢这个项目

- ⭐ Star 项目
- 📢 分享给朋友
- 💡 提出建议
- 🐛 报告Bug
- 📝 完善文档

感谢使用 AgiQuant Web！
