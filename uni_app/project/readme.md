uni_app/
├── project/
│   ├── pages/
│   │   ├── index/
│   │   │   ├── index.vue          # 首页 - 仪表盘
│   │   │   └── index.scss
│   │   ├── positions/
│   │   │   ├── index.vue          # 持仓页面
│   │   │   └── index.scss
│   │   ├── strategy/
│   │   │   ├── index.vue          # 策略管理页面
│   │   │   └── index.scss
│   │   ├── trades/
│   │   │   ├── index.vue          # 交易记录页面
│   │   │   └── index.scss
│   │   └── login/
│   │       ├── index.vue          # 登录页面
│   │       └── index.scss
│   ├── api/
│   │   ├── index.js               # API 统一封装
│   │   └── config.js              # API 配置
│   ├── store/
│   │   ├── index.js               # Vuex 状态管理
│   │   └── modules/
│   │       ├── user.js            # 用户模块
│   │       └── portfolio.js       # 投资组合模块
│   ├── utils/
│   │   ├── request.js             # HTTP 请求封装
│   │   ├── auth.js                # 鉴权工具
│   │   └── format.js              # 格式化工具
│   ├── static/
│   │   ├── images/
│   │   └── icons/
│   ├── App.vue                    # 应用根组件
│   ├── main.js                    # 应用入口
│   ├── manifest.json              # 应用配置
│   ├── pages.json                 # 页面路由配置
│   ├── uni.scss                   # 全局样式
│   └── package.json               # 项目依赖
└── api_gateway.py                 # 服务端适配层