## uni_app 模块完整目录与文件结构

```
uni_app/
├── api_gateway.py                          # 服务端适配层（FastAPI 路由）
│
└── project/                                # uni-app 项目主目录
    ├── App.vue                             # 应用根组件
    ├── main.js                             # 应用入口文件
    ├── manifest.json                       # 应用配置文件
    ├── pages.json                          # 页面路由 + TabBar 配置
    ├── uni.scss                            # 全局 SCSS 样式
    ├── package.json                        # npm 依赖管理
    │
    ├── components/                         # 公共组件
    │   └── EmptyState.vue                  # 空状态组件
    │
    ├── api/                                # API 封装层
    │   ├── config.js                       # API 环境配置
    │   └── index.js                        # API 统一封装
    │
    ├── store/                              # Vuex 状态管理
    │   ├── index.js                        # Store 主入口
    │   └── modules/
    │       ├── user.js                     # 用户模块
    │       └── portfolio.js                # 投资组合模块
    │
    ├── utils/                              # 工具函数
    │   ├── request.js                      # HTTP 请求封装
    │   ├── auth.js                         # 认证工具
    │   └── format.js                       # 格式化工具
    │
    ├── static/                             # 静态资源
    │   ├── images/                         # 图片资源
    │   │   ├── logo.png                    # 应用 Logo（登录页）
    │   │   └── splash.png                  # 启动页背景图
    │   └── uniicons.ttf                    # uni-ui 图标字体文件
    │
    └── pages/                              # 页面组件
        ├── index/                          # 首页（仪表盘）
        │   └── index.vue
        ├── positions/                      # 持仓管理
        │   └── index.vue
        ├── strategy/                       # 策略管理
        │   └── index.vue
        ├── trades/                         # 交易记录
        │   └── index.vue
        └── login/                          # 登录页面
            └── index.vue
```

---

## 文件统计

| 目录 | 文件数 | 说明 |
|------|--------|------|
| 根目录 | 1 | `api_gateway.py` |
| `project/` | 7 | 配置 + 入口文件 |
| `project/components/` | 1 | 公共组件 |
| `project/api/` | 2 | API 封装 |
| `project/store/` | 1 + 2 modules | Vuex 状态管理 |
| `project/utils/` | 3 | 工具函数 |
| `project/static/` | 2 + 1 font | 静态资源 |
| `project/pages/` | 5 | 页面组件 |
| **总计** | **约 25 个文件** | |

---

## 页面路由说明

| 路径 | 页面 | TabBar |
|------|------|--------|
| `pages/index/index` | 仪表盘 | ✅ 首页 |
| `pages/positions/index` | 持仓管理 | ✅ 持仓 |
| `pages/strategy/index` | 策略管理 | ✅ 策略 |
| `pages/trades/index` | 交易记录 | ✅ 交易 |
| `pages/login/index` | 登录 | ❌ |

---

## TabBar 图标（字体图标方案）

| 页面 | 图标 | Unicode |
|------|------|---------|
| 首页 | 首页 | `\ue6b8` |
| 持仓 | 钱包 | `\ue6b9` |
| 策略 | 齿轮 | `\ue6ba` |
| 交易 | 列表 | `\ue6bb` |

字体文件：`static/uniicons.ttf`（从 `@dcloudio/uni-ui` 复制）