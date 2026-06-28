# AgiQuant 前端功能测试用例说明书

| 属性 | 内容 |
|------|------|
| 文档编号 | AGQ-TEST-2026-V1 |
| 版本 | 1.0 |
| 状态 | 正式发布 |
| 日期 | 2026-06-28 |
| 测试范围 | 行情中心、K线图表、数据源配置与管理 |
| 测试方法 | Playwright 浏览器自动化 + 人工验证 |

---

## 目录

1. [测试环境准备](#1-测试环境准备)
2. [行情中心测试用例 (Market Center)](#2-行情中心测试用例)
3. [K线图表测试用例 (K-line Chart)](#3-k线图表测试用例)
4. [数据源配置与管理测试用例 (Data Source Config)](#4-数据源配置与管理测试用例)
5. [交易接口管理测试用例 (Trading Interface Config)](#5-交易接口管理测试用例)
6. [测试数据与预期结果汇总](#6-测试数据与预期结果汇总)

---

## 1. 测试环境准备

### 1.1 服务启动

```bash
# 终端1：启动后端服务
cd /home/liebin/dev/git/agiquant
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000

# 终端2：启动前端开发服务器
cd /home/liebin/dev/git/agiquant/src/web
npx vite --port 5173
```

### 1.2 测试入口 URL

| 页面 | URL |
|------|-----|
| 行情中心 | `http://localhost:5173/market` |
| K线图表 | `http://localhost:5173/kline/zs_000001` |
| 数据源管理 | `http://localhost:5173/datasource` |
| 交易接口管理 | `http://localhost:5173/trading-interface` |
| 登录页 | `http://localhost:5173/login` |

### 1.3 测试前提

- 后端 API 服务正常运行在 8000 端口
- 前端 Vite 开发服务器正常运行在 5173 端口
- 测试前已登录（如需要）

---

## 2. 行情中心测试用例

### 2.1 市场树导航

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| MC-001 | 页面加载 | 访问 `/market` | 页面正常渲染，左侧市场树可见，右侧行情表格可见 | 页面加载完成，无控制台错误 |
| MC-002 | 市场树节点渲染 | 检查市场树 | 显示8个一级节点：⭐自选、📊A股、💰基金、📈股指、🛢️期货、🇭🇰港股、🇺🇸美股、📦其他 | 检查 DOM 中 .tree-node 数量 ≥ 8 |
| MC-003 | 点击"自选"节点 | 点击⭐自选节点 | 节点高亮（.active类），右侧表格刷新 | 节点 class 含 active |
| MC-004 | 点击"A股"节点 | 点击📊A股节点 | 显示二级子节点（上证主板/深证主板/创业板/科创板/北交所），右侧表格筛选A股 | .sub-tree 可见，.sub-node 数量 = 5 |
| MC-005 | 点击二级节点 | 点击"创业板" | 二级节点高亮，右侧表格筛选创业板品种 | 筛选条件变为创业板 |
| MC-006 | 点击"期货"节点 | 点击🛢️期货节点 | 显示6个二级子节点（上期所/大商所/郑商所/中金所/能源中心/广期所） | .sub-node 数量 = 6 |
| MC-007 | 默认选中 | 首次加载 | 默认选中"自选"节点 | activeMarket === 'star' |

### 2.2 行情表格

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| MC-101 | 表格列渲染 | 查看表格列 | 默认显示全部12列：星标、代码、名称、交易所、最新价、涨跌额、涨跌幅、成交量、成交额、开盘、最高、最低、昨收、操作 | 检查表头列数 |
| MC-102 | 涨跌颜色 | 查看涨跌品种 | 上涨显示红色（price-up），下跌显示绿色（price-down），平盘灰色 | 检查 span 的 class |
| MC-103 | 成交量格式化 | 查看成交量列 | ≥10000 显示为 X.X万，<10000 显示原始数字 | 格式符合 fmtVol 逻辑 |
| MC-104 | 放量标记 | 查看成交量异常品种 | 当成交量 > 5日均量×2 时，显示🔥标记 | 检查 .spike-badge 元素 |
| MC-105 | 行双击 | 双击某一行 | 打开新标签页，跳转到 K线图表页 `/kline/{symbol}` | window.open 被调用，参数正确 |
| MC-106 | 右键菜单 | 右键点击表格行 | 显示右键菜单：添加到自选、打开K线图表 | .ctx-menu 可见 |
| MC-107 | 右键-添加到自选 | 点击"添加到自选" | 菜单关闭，该品种加入自选列表 | localStorage 中 agiquant_stars 包含该 symbol |
| MC-108 | 右键-打开K线 | 点击"打开K线图表" | 菜单关闭，打开新标签页 | window.open 被调用 |
| MC-109 | 右键菜单关闭 | 点击菜单外部区域 | 右键菜单消失 | .ctx-menu display:none |
| MC-110 | 星标按钮 | 点击☆按钮 | 变为★，加入自选；再次点击变为☆，移除自选 | localStorage 更新 |
| MC-111 | K线按钮 | 点击"K线"操作按钮 | 打开新标签页跳转到 K线图表页 | window.open 被调用 |

### 2.3 工具栏

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| MC-201 | 搜索功能 | 在搜索框输入代码/名称 | 表格数据按关键词过滤 | 表格 items 更新 |
| MC-202 | 市场筛选 | 选择市场筛选下拉 | 表格数据按所选市场筛选 | 筛选生效 |
| MC-203 | 仅自选开关 | 切换"仅自选"开关 | 仅显示自选品种 | 开关状态正确 |
| MC-204 | 统计信息 | 查看统计栏 | 显示"品种 N / 涨 M / 跌 K / 平 J" | 统计数字与表格数据一致 |
| MC-205 | 刷新按钮 | 点击"刷新"按钮 | 重新加载数据，loading 状态显示 | loading 短暂为 true |
| MC-206 | 列设置 | 点击"列设置"，勾选/取消列 | 表格列动态显示/隐藏 | 对应列 v-if 生效 |

### 2.4 分页

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| MC-301 | 分页显示 | 查看分页器 | 显示 prev, pager, next, total | el-pagination 正常渲染 |
| MC-302 | 翻页 | 点击下一页 | 页码变化，数据刷新 | page 值更新 |

---

## 3. K线图表测试用例

### 3.1 品种信息栏

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| KL-001 | 页面加载 | 访问 `/kline/zs_000001` | 品种信息栏显示代码、名称、最新价、涨跌额、涨跌幅 | info-bar 卡片可见 |
| KL-002 | 价格颜色 | 查看最新价 | 上涨红色（price-up），下跌绿色（price-down） | 检查 class |
| KL-003 | OHLCV 数据 | 查看第二行信息 | 显示 开/高/低/昨收/量 | 各字段非空 |
| KL-004 | 星标按钮 | 点击"☆ 加入自选" | 变为"★ 已自选" | 文本切换 |
| KL-005 | 无参数访问 | 访问 `/kline` | 默认加载 zs_000001 | symbol 默认值生效 |

### 3.2 K线图核心功能

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| KL-101 | 图表渲染 | 页面加载后 | ECharts 图表正确渲染，显示蜡烛图 | chartDom 中存在 canvas |
| KL-102 | 周期切换 | 点击"日线"→"周线"→"1分" | 图表重新加载对应周期数据 | period 变化，loadKline 被调用 |
| KL-103 | MA 指标 | 默认选中 MA | 主图显示 MA5(黄色)、MA10(蓝色)、MA20(紫色)、MA60(橙色) | legend 包含 MA5/MA10/MA20/MA60 |
| KL-104 | EMA 指标 | 切换到 EMA | 主图显示 EMA5/EMA10/EMA20/EMA60 | legend 包含 EMA5/EMA10/EMA20/EMA60 |
| KL-105 | BOLL 指标 | 切换到 BOLL | 主图显示布林上轨(虚线)、中轨(黄色)、下轨(虚线) | legend 包含 BOLL上轨/中轨/下轨 |
| KL-106 | VOL 副图 | 默认选中 VOL | 副图显示红绿柱状成交量 | 副图 yAxis name = '成交量' |
| KL-107 | MACD 副图 | 切换到 MACD | 副图显示 DIF(黄色线)、DEA(蓝色线)、MACD(红绿柱) | 副图 yAxis name = 'MACD' |
| KL-108 | RSI 副图 | 切换到 RSI | 副图显示 RSI6/RSI12/RSI24 三条线 | 副图 yAxis name = 'RSI' |
| KL-109 | KDJ 副图 | 切换到 KDJ | 副图显示 K(黄)/D(蓝)/J(紫) 三条线 | 副图 yAxis name = 'KDJ' |
| KL-110 | WR 副图 | 切换到 WR | 副图显示 WR 线+半透明填充区域 | 副图 yAxis name = 'WR' |
| KL-111 | OBV 副图 | 切换到 OBV | 副图显示 OBV 线+半透明填充区域 | 副图 yAxis name = 'OBV' |
| KL-112 | 数据缩放 | 底部滑块拖动 | 图表范围随滑块变化 | dataZoom 正常 |
| KL-113 | 鼠标滚轮缩放 | 鼠标滚轮滚动 | 图表放大/缩小 | inside dataZoom 生效 |
| KL-114 | 重置视图 | 点击"重置视图" | 图表恢复到默认范围 | dispatchAction restore |

### 3.3 绘图工具

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| KL-201 | 十字光标 | 点击"✚"按钮 | 按钮变为 primary 类型，tooltip 使用 cross 类型 | drawTool === 'cross' |
| KL-202 | 线段工具 | 点击"╱"按钮 | 按钮高亮 | drawTool === 'line' |
| KL-203 | 矩形工具 | 点击"▭"按钮 | 按钮高亮 | drawTool === 'rect' |
| KL-204 | 斐波那契 | 点击"F"按钮 | 按钮高亮 | drawTool === 'fib' |
| KL-205 | 江恩角度线 | 点击"G"按钮 | 按钮高亮 | drawTool === 'gann' |
| KL-206 | 切换取消 | 再次点击已选工具 | 按钮取消高亮 | drawTool === '' |
| KL-207 | 重置取消工具 | 点击"重置视图" | 绘图工具取消 | drawTool === '' |

### 3.4 AI解盘面板

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| KL-301 | 打开面板 | 点击"🤖 AI解盘"按钮 | 右侧面板展开（宽度328px），按钮变为 primary 类型 | aiPanelVisible === true |
| KL-302 | 关闭面板 | 再次点击按钮 | 面板折叠 | aiPanelVisible === false |
| KL-303 | 初始状态 | 首次打开面板 | 显示空状态："点击'刷新分析'获取AI解盘" | el-empty 可见 |
| KL-304 | 刷新分析 | 点击"刷新分析"按钮 | 显示 loading 状态，获取 AI 分析数据 | aiLoading === true |
| KL-305 | 趋势判断 | AI数据返回后 | 显示趋势方向标签 + 描述文字 | aiData.trend 有值 |
| KL-306 | 形态识别 | AI数据返回后 | 显示形态名称 + 置信度进度条 | aiData.patterns 渲染 |
| KL-307 | 支撑/压力位 | AI数据返回后 | 显示红色压力位数值 + 绿色支撑位数值 | aiData.support_resistance 渲染 |
| KL-308 | 技术指标 | AI数据返回后 | 显示6个指标网格（MA5/MA10/MA20/MACD/RSI14/KDJ-K） | aiData.indicators 渲染 |
| KL-309 | AI综合解读 | AI数据返回后 | 显示自然语言分析文字 | aiData.ai_interpretation 有文本 |
| KL-310 | 免责声明 | AI数据返回后 | 显示"⚠️ 以上分析由AI生成，仅供参考..." | ai-disclaimer 可见 |
| KL-311 | 冷却计时 | 刷新分析后 | 按钮显示"300s后刷新"并倒计时 | aiCooldown > 0，按钮 disabled |
| KL-312 | 冷却结束 | 等待300秒（测试中缩短为验证逻辑） | 按钮恢复为"刷新分析"可点击 | aiCooldown === 0 |
| KL-313 | 图表宽度调整 | AI面板打开/关闭 | 图表区域宽度相应变化（with-panel 类切换） | .chart-area 样式变化 |

---

## 4. 数据源配置与管理测试用例

### 4.1 页面布局

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-001 | 页面加载 | 访问 `/datasource` | 页面正常渲染，路由状态面板+类型树+卡片列表+优先级配置可见 | 4个主要区域存在 |
| DS-002 | 路由状态面板 | 查看顶部面板 | 显示6个市场的路由状态小卡片（期货/A股/基金/指数/港股/美股） | .route-mini-card 数量 = 6 |
| DS-003 | 路由状态标签 | 查看路由标签 | 每个市场显示当前活跃数据源名称，标签颜色按状态变化 | el-tag 内容非空 |
| DS-004 | 类型树渲染 | 查看左侧类型树 | 5个分类节点：📊全部、🛢️期货、📈股票、🌐全市场、📡HTTP、🏠内置 | .tree-node-parent 数量 ≥ 5 |
| DS-005 | 类型树计数 | 查看节点后的数字 | 每个节点显示该分类下的数据源数量 | .node-count 显示数字 |

### 4.2 类型树交互

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-101 | 点击分类 | 点击"期货"节点 | 节点高亮（active类），展开子节点（TqSdk/CTP/Sina） | .tree-children 不再 collapsed |
| DS-102 | 点击子节点 | 点击"TqSdk" | 子节点高亮，右侧仅显示 TqSdk 卡片 | filteredSources 只含 TqSdk |
| DS-103 | 点击"全部" | 点击"📊全部" | 显示所有数据源 | filteredSources === sources |
| DS-104 | 点击"内置" | 点击"🏠内置" | 仅显示 Builtin 卡片 | filteredSources 只含 Builtin |
| DS-105 | 节点切换 | 先点A再点B | A失去高亮，B高亮，子节点折叠 | activeType 正确更新 |

### 4.3 数据源卡片

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-201 | 卡片渲染 | 查看卡片区域 | 每个数据源渲染为一张卡片，包含名称、描述、状态、标签、能力、信息、操作 | .source-card 数量 > 0 |
| DS-202 | 状态指示灯 | 查看状态圆点 | 健康=绿色(healthy)，降级=黄色(degraded)，不可用=红色(error)，禁用=灰色(disabled) | .status-dot 对应 class |
| DS-203 | 状态文字 | 查看状态文字 | 显示"健康"/"降级"/"不可用"/"未知"/"未配置"等 | .status-text 有内容 |
| DS-204 | 延迟显示 | 查看延迟 | 已连接数据源显示延迟毫秒数 | .status-latency 显示 "XXms" |
| DS-205 | 市场标签 | 查看标签行 | 显示数据源支持的市场标签列表 | .card-tags 中 el-tag 数量 |
| DS-206 | 能力指示 | 查看能力行 | 实时/历史K线/Tick 用亮暗色区分是否支持 | .card-capabilities 中 span.on |
| DS-207 | 信息行 | 查看信息行 | 显示优先级、依赖包名、最后数据时间 | .card-info 有内容 |
| DS-208 | 禁用卡片样式 | 查看 Builtin 外的禁用卡片 | opacity 降低，背景变灰 | .disabled 类生效 |
| DS-209 | 错误状态卡片 | 查看状态异常卡片 | 边框变为红色 | .status-error 类生效 |

### 4.4 卡片操作

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-301 | 测试连接 | 点击"测试连接"按钮 | 调用 checkDatasource API，显示成功/失败消息 | ElMessage 弹出 |
| DS-302 | 编辑按钮 | 点击"编辑"按钮 | 打开编辑弹窗，进入 Step 2 配置参数 | editDialog.visible === true, step === 1 |
| DS-303 | 启用/禁用 | 切换 el-switch | 调用 enableDatasource/disableDatasource API，状态切换 | src.enabled 变化 |
| DS-304 | 强制路由 | 点击"强制路由" | 打开强制路由弹窗，输入品种代码 | forceDialog.visible === true |
| DS-305 | 强制路由确认 | 输入 rb888，点击确认 | 显示成功消息 | ElMessage.success |

### 4.5 搜索过滤

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-401 | 名称搜索 | 输入"Tq" | 过滤显示包含 Tq 的数据源 | filteredSources 匹配 |
| DS-402 | 清空搜索 | 清空搜索框 | 恢复显示全部 | filteredSources 恢复 |
| DS-403 | 搜索+分类 | 选择"期货"+搜索"CTP" | 交集过滤 | filteredSources 同时满足两个条件 |

### 4.6 添加/编辑数据源弹窗

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-501 | 打开添加弹窗 | 点击"添加数据源" | 弹窗显示，Step 1 选择类型，表单为空 | editDialog.visible && step === 0 |
| DS-502 | 步骤指示 | 查看步骤条 | 显示 3 个步骤：选择类型 → 配置参数 → 测试保存 | el-steps 3 个步骤 |
| DS-503 | 选择类型 | 下拉选择"TqSdk" | 动态加载 TqSdk 配置模板字段 | onTypeSelect 触发 |
| DS-504 | 类型筛选 | 在类型下拉搜索 | 可以搜索过滤数据源类型 | el-select filterable |
| DS-505 | 自定义名称 | 输入"我的TqSdk主源" | 输入框正常 | editDialog.displayName 更新 |
| DS-506 | 支持市场 | 勾选"期货""A股" | 复选框选中 | editDialog.markets 更新 |
| DS-507 | 数据类型 | 勾选/取消"实时""历史K线""Tick" | 复选框选中 | editDialog.dataTypes 更新 |
| DS-508 | 下一步(无类型) | 未选类型点下一步 | 按钮 disabled，无法进入 | 按钮 disabled |
| DS-509 | 下一步(有类型) | 选择类型后点下一步 | 进入 Step 2，显示动态配置表单 | step === 1 |
| DS-510 | 动态表单渲染 | 查看 Step 2 表单 | 根据类型显示对应字段（如 TqSdk 显示用户名+密码） | configFields 渲染 |
| DS-511 | 密码字段 | 查看密码输入框 | 密码字段 type=password，可切换显示/隐藏 | show-password 属性 |
| DS-512 | 优先级设置 | 调整优先级数字 | el-input-number 正常增减 | editDialog.priority 更新 |
| DS-513 | 备注输入 | 输入备注 | textarea 正常 | editDialog.remark 更新 |
| DS-514 | 上一步 | 点击"上一步" | 回到 Step 1 | step === 0 |
| DS-515 | 进入 Step 3 | 点击"下一步" | 进入 Step 3，显示配置摘要 | step === 2 |
| DS-516 | 测试连接 | 点击"测试连接" | 调用 checkDatasource API | editDialog.testing = true |
| DS-517 | 测试成功 | API返回成功 | 显示绿色成功提示 + 延迟 | testResult.success === true |
| DS-518 | 测试失败 | API返回失败 | 显示红色错误提示 | testResult.success === false |
| DS-519 | 保存配置 | 点击"保存" | 调用 saveDatasourceConfig API，关闭弹窗 | editDialog.visible = false |
| DS-520 | 取消 | 点击"取消" | 关闭弹窗 | editDialog.visible = false |

### 4.7 市场优先级配置

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-601 | Tab 切换 | 点击"期货"→"A股"→"港股" | 切换市场优先级列表 | priorityTab 更新 |
| DS-602 | 优先级列表 | 查看期货优先级 | 显示排序后的数据源列表（带序号） | .priority-drag-item 渲染 |
| DS-603 | 启用/禁用 | 切换某数据源开关 | 调用 savePriority API | 开关状态切换 |
| DS-604 | 恢复默认 | 点击"恢复默认" | 弹出确认框，确认后重置 | ElMessageBox.confirm |
| DS-605 | Builtin 样式 | 查看 Builtin 项 | 绿色背景（builtin 类） | .priority-drag-item.builtin |

### 4.8 路由状态刷新

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| DS-701 | 刷新路由状态 | 点击路由面板"刷新"按钮 | 调用 getGatewayRoutingStatus API | routingLoading 变化 |
| DS-702 | 数据刷新 | 点击主"刷新"按钮 | 重新加载数据源列表和路由状态 | loadData 和 loadRoutingStatus 触发 |

---

## 5. 交易接口管理测试用例

### 5.1 页面布局

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| TI-001 | 页面加载 | 访问 `/trading-interface` | 页面正常渲染：路由状态+账户模式说明+工具栏+卡片列表+降级策略 | 5个主要区域存在 |
| TI-002 | 路由状态面板 | 查看顶部面板 | 显示4个市场（期货/股票/基金/期权）的交易路由状态 | .route-mini 数量 = 4 |
| TI-003 | 账户模式说明 | 查看说明卡片 | 显示🏠内置仿真 / 🟡外部仿真 / 🔴实盘 三种模式说明 | .mode-explain 可见 |
| TI-004 | 工具栏 | 查看操作栏 | 搜索框 + "添加接口" + "刷新"按钮 | .toolbar 渲染 |

### 5.2 接口卡片

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| TI-101 | 卡片渲染 | 查看卡片区域 | 每个接口渲染为卡片，包含名称、模式标签、类型、市场、状态、操作 | .iface-card 数量 > 0 |
| TI-102 | 账户模式标签 | 查看模式标签 | 实盘=🔴红色danger标签，外部仿真=🟡黄色warning标签 | el-tag type 正确 |
| TI-103 | 主备角色 | 查看主备标签 | 主接口显示"主接口"蓝色标签，备用显示"备用"橙色标签 | .role-badge 对应类 |
| TI-104 | 连接状态 | 查看状态指示灯 | 已连接=绿色，已断开=红色，认证失败=黄色 | .status-dot 对应 class |
| TI-105 | BrokerID | 查看 BrokerID | 如果存在则显示 | .iface-info-row 有 BrokerID 文本 |
| TI-106 | 活跃订单 | 查看活跃订单数 | 如果存在则显示 | active_orders 字段渲染 |
| TI-107 | 连接历史 | 点击展开连接历史 | 显示测试日志列表 | el-collapse 展开 |
| TI-108 | 连接历史条目 | 查看日志条目 | 显示时间、成功/失败标签、延迟、错误信息、自动/手动 | .test-log 渲染 |

### 5.3 卡片操作

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| TI-201 | 测试连接 | 点击"测试连接" | 调用 checkTradingInterface API，更新状态和日志 | ElMessage + 状态更新 |
| TI-202 | 编辑按钮 | 点击"编辑" | 打开编辑弹窗 | editDialog.visible = true |
| TI-203 | 设为备用/设为主 | 点击切换按钮 | 调用 updateTradingInterfaceConfig API | 角色标签切换 |
| TI-204 | 启用/禁用 | 切换开关 | 调用 API 切换状态 | iface.enabled 变化 |
| TI-205 | 删除 | 点击"删除" | 弹出确认框，确认后删除 | ElMessageBox.confirm |
| TI-206 | 系统接口限制 | 对系统注册接口操作 | 显示提示"系统注册接口无法..." | ElMessage.info |

### 5.4 添加/编辑弹窗

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| TI-301 | 打开添加弹窗 | 点击"添加接口" | 弹窗显示，3步指示：基本配置→接口参数→测试保存 | editDialog.visible && step === 0 |
| TI-302 | 配置名称 | 输入名称 | 正常输入 | editDialog.configName 更新 |
| TI-303 | 接口类型选择 | 选择"CTP" | 动态加载 CTP 配置模板 | onExecTypeSelect 触发 |
| TI-304 | 账户模式 | 选择"外部仿真"/"实盘" | Radio 切换 | editDialog.accountMode 更新 |
| TI-305 | 主备角色 | 选择"主接口"/"备用接口" | Radio 切换 | editDialog.isPrimary 更新 |
| TI-306 | 下一步 | 点击"下一步" | 进入 Step 2，显示动态配置表单 | step === 1 |
| TI-307 | 动态表单 | 查看 Step 2 | CTP 显示 TD地址/MD地址/BrokerID/UserID/Password/AppID/AuthCode | configFields 渲染 |
| TI-308 | 密码字段 | 查看密码输入框 | type=password，可切换显示 | show-password 属性 |
| TI-309 | 上一步 | 点击"上一步" | 回到 Step 1 | step === 0 |
| TI-310 | 进入 Step 3 | 点击"下一步" | 显示配置摘要 | step === 2 |
| TI-311 | 测试连接 | 点击"测试连接" | 调用 checkTradingInterface API | editDialog.testing = true |
| TI-312 | 保存 | 点击"保存" | 调用 createTradingInterfaceConfig API | editDialog.visible = false |

### 5.5 降级策略配置

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| TI-401 | Tab 切换 | 点击"期货"→"股票" | 切换降级策略列表 | degradeTab 更新 |
| TI-402 | 降级列表 | 查看列表 | 显示排序后的接口列表（带序号） | .degrade-item 渲染 |
| TI-403 | 启用/禁用 | 切换开关 | 调用 saveGatewayPriorities API | 开关状态切换 |
| TI-404 | 恢复默认 | 点击"恢复默认" | 弹出确认框 | ElMessageBox.confirm |

### 5.6 搜索过滤

| 用例ID | 测试项 | 操作步骤 | 预期结果 | 验证方法 |
|--------|--------|----------|----------|----------|
| TI-501 | 名称搜索 | 输入"CTP" | 过滤显示名称包含 CTP 的接口 | filteredInterfaces 匹配 |
| TI-502 | 清空搜索 | 清空搜索框 | 恢复显示全部 | filteredInterfaces 恢复 |

---

## 6. 测试数据与预期结果汇总

### 6.1 数据源默认数据

| 名称 | 状态 | 市场 | 启用 |
|------|------|------|------|
| Sina | connected | 国内期货 | ✅ |
| Tencent | connected | A股,基金 | ✅ |
| Sohu | connected | 股指 | ✅ |
| Builtin | connected | 国内期货,A股 | ✅ |
| Tushare | not_configured | 股票,期货,基金,指数 | ❌ |
| AKShare | not_configured | 股票,期货,基金 | ❌ |
| TqSdk | not_configured | 国内期货 | ❌ |

### 6.2 API 端点验证

| 接口 | 方法 | 路径 | 返回 |
|------|------|------|------|
| 数据源列表 | GET | `/api/v1/config/data_sources` | `{ items: [...] }` |
| 数据源配置模板 | GET | `/api/v1/config/data_sources/{name}/config-template` | `{ fields: [...] }` |
| 数据源配置保存 | PUT | `/api/v1/config/data_sources/{name}/config` | `{ message: "..." }` |
| 交易接口列表 | GET | `/api/v1/config/trading_interfaces` | `{ items: [...] }` |
| 交易接口配置模板 | GET | `/api/v1/config/trading_interfaces/{name}/config-template` | `{ fields: [...] }` |
| 交易接口配置保存 | PUT | `/api/v1/config/trading_interfaces/{name}/config` | `{ message: "..." }` |
| 市场板块 | GET | `/api/v1/config/market/sectors` | `{ sectors: [...] }` |
| AI分析 | GET | `/api/v1/config/market/ai-analysis/{symbol}` | `{ trend, patterns, ... }` |
| 行情数据 | GET | `/api/v1/market/data` | `{ items: [...], total: N }` |
| 指数行情 | GET | `/api/v1/market/indices` | `{ items: [...] }` |
| 批量Tick | POST | `/api/v1/market/batch-tick` | `{ symbol: tick }` |
| K线数据 | GET | `/api/v1/kline/data` | `{ data: [...] }` |
| Tick数据 | GET | `/api/v1/kline/tick/{symbol}` | tick 对象 |

### 6.3 测试通过标准

- 所有页面正常渲染，无 JavaScript 错误
- 所有交互操作（点击、输入、切换）响应正确
- API 调用返回预期数据格式
- 页面布局与设计文档一致
- 无 console.error 输出
