# AgiQuant API 设计规范

**版本**：V1.0
**制定日期**：2026年6月19日


## 一、设计原则

| 原则 | 说明 |
|------|------|
| **RESTful风格** | 使用标准HTTP方法，资源导向设计 |
| **统一响应格式** | 所有API返回一致的JSON结构 |
| **版本控制** | URL路径中包含版本号（如 `/api/v1/`） |
| **错误处理** | 使用标准HTTP状态码 + 业务错误码 |
| **认证授权** | 使用JWT Bearer Token |
| **输入验证** | 使用Pydantic进行请求体验证 |


## 二、URL规范

### 2.1 基本格式

```
/api/{version}/{resource}[/{id}][/{sub-resource}]
```

### 2.2 示例

| 用途 | URL |
|------|-----|
| 获取资源列表 | `GET /api/v1/portfolio/positions` |
| 获取单个资源 | `GET /api/v1/portfolio/positions/{symbol}` |
| 创建资源 | `POST /api/v1/accounts/` |
| 更新资源 | `PUT /api/v1/accounts/{account_id}` |
| 删除资源 | `DELETE /api/v1/accounts/{account_id}` |
| 执行动作 | `POST /api/v1/strategy/{strategy_id}/start` |

### 2.3 命名规范

| 规范 | 说明 | 示例 |
|------|------|------|
| **小写** | 全部使用小写字母 | `/portfolio` |
| **复数** | 资源名使用复数形式 | `/positions` |
| **连字符** | 多个单词使用连字符 | `/third-party-config` |
| **动词** | 操作使用动词 | `/start`、`/stop`、`/sync` |


## 三、请求规范

### 3.1 HTTP方法

| 方法 | 用途 | 示例 |
|------|------|------|
| `GET` | 获取资源 | `GET /api/v1/portfolio/summary` |
| `POST` | 创建资源或执行动作 | `POST /api/v1/accounts/` |
| `PUT` | 全量更新资源 | `PUT /api/v1/accounts/{id}` |
| `PATCH` | 部分更新资源 | `PATCH /api/v1/accounts/{id}` |
| `DELETE` | 删除资源 | `DELETE /api/v1/accounts/{id}` |

### 3.2 请求头

| 头字段 | 要求 | 示例 |
|--------|------|------|
| `Content-Type` | 必须 | `application/json` |
| `Authorization` | 认证接口必须 | `Bearer {token}` |
| `Accept` | 推荐 | `application/json` |
| `Accept-Language` | 可选 | `zh-CN` |

### 3.3 分页参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `page` | integer | 1 | 页码（从1开始） |
| `limit` | integer | 20 | 每页数量（最大100） |
| `sort` | string | - | 排序字段 |
| `order` | string | `asc` | 排序方向（asc/desc） |


## 四、响应规范

### 4.1 统一响应格式

**成功响应**：

```json
{
  "code": 0,
  "message": "success",
  "data": { ... },
  "timestamp": "2026-06-19T10:30:00Z"
}
```

**列表响应**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [ ... ],
    "total": 100,
    "page": 1,
    "limit": 20
  },
  "timestamp": "2026-06-19T10:30:00Z"
}
```

**错误响应**：

```json
{
  "code": 1001,
  "message": "参数错误：symbol 不能为空",
  "details": {
    "field": "symbol",
    "error": "required"
  },
  "timestamp": "2026-06-19T10:30:00Z"
}
```

### 4.2 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | integer | 业务状态码（0表示成功） |
| `message` | string | 响应消息 |
| `data` | object/array | 响应数据 |
| `timestamp` | string | ISO 8601 时间戳 |

### 4.3 HTTP状态码

| 状态码 | 说明 | 使用场景 |
|--------|------|----------|
| `200` | OK | 请求成功 |
| `201` | Created | 资源创建成功 |
| `204` | No Content | 删除成功 |
| `400` | Bad Request | 参数错误 |
| `401` | Unauthorized | 未认证 |
| `403` | Forbidden | 无权限 |
| `404` | Not Found | 资源不存在 |
| `409` | Conflict | 资源冲突 |
| `422` | Unprocessable | 验证失败 |
| `429` | Too Many Requests | 请求过频 |
| `500` | Internal Error | 服务器内部错误 |


## 五、错误码规范

### 5.1 错误码范围

| 范围 | 类别 | 说明 |
|------|------|------|
| 0 | 成功 | 请求成功 |
| 1000-1999 | 参数错误 | 请求参数验证失败 |
| 2000-2999 | 认证错误 | 认证/授权失败 |
| 3000-3999 | 业务错误 | 业务逻辑校验失败 |
| 4000-4999 | 资源错误 | 资源不存在/冲突 |
| 5000-5999 | 系统错误 | 服务器内部错误 |
| 9000-9999 | 第三方错误 | 外部服务异常 |

### 5.2 常用错误码

| 错误码 | 说明 |
|--------|------|
| 0 | 成功 |
| 1001 | 参数缺失 |
| 1002 | 参数格式错误 |
| 1003 | 参数值无效 |
| 2001 | Token无效或过期 |
| 2002 | 权限不足 |
| 3001 | 策略已运行 |
| 3002 | 策略未运行 |
| 3003 | 风控拒绝 |
| 4001 | 资源不存在 |
| 4002 | 资源已存在 |
| 5001 | 数据库错误 |
| 5002 | 服务内部错误 |
| 9001 | 第三方服务连接失败 |
| 9002 | 第三方服务超时 |


## 六、认证规范

### 6.1 JWT认证流程

```
1. 用户登录 → POST /api/v1/auth/login
2. 服务端验证 → 返回 JWT Token
3. 客户端携带 Token → Authorization: Bearer {token}
4. 服务端验证 Token → 放行或拒绝
```

### 6.2 Token规范

| 字段 | 说明 |
|------|------|
| 算法 | HS256 |
| 有效期 | 24小时（可配置） |
| Refresh Token | 7天（可配置） |

### 6.3 认证接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/auth/login` | POST | 登录获取Token |
| `/api/v1/auth/logout` | POST | 退出登录 |
| `/api/v1/auth/refresh` | POST | 刷新Token |
| `/api/v1/auth/me` | GET | 获取当前用户信息 |


## 七、日志规范

### 7.1 请求日志

```json
{
  "level": "INFO",
  "method": "GET",
  "path": "/api/v1/portfolio/summary",
  "status": 200,
  "duration_ms": 45,
  "client_ip": "192.168.1.1",
  "user_id": "user_001"
}
```

### 7.2 错误日志

```json
{
  "level": "ERROR",
  "method": "POST",
  "path": "/api/v1/strategy/trend_v1/start",
  "status": 500,
  "error": "Strategy not found",
  "stack_trace": "...",
  "client_ip": "192.168.1.1"
}
```


## 八、接口设计示例

### 8.1 获取策略列表

**请求**：

```
GET /api/v1/strategy/list
Authorization: Bearer {token}
```

**响应**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "trend_v1": {
      "status": "running",
      "symbol": "rb2401.SHFE",
      "mode": "sim",
      "enabled": true,
      "positions_count": 2
    }
  },
  "timestamp": "2026-06-19T10:30:00Z"
}
```

### 8.2 启动策略

**请求**：

```
POST /api/v1/strategy/trend_v1/start
Authorization: Bearer {token}
```

**响应**：

```json
{
  "code": 0,
  "message": "策略已启动",
  "data": {
    "strategy_id": "trend_v1",
    "status": "running"
  },
  "timestamp": "2026-06-19T10:30:00Z"
}
```

### 8.3 错误响应示例

```json
{
  "code": 3001,
  "message": "策略已在运行中",
  "data": {
    "strategy_id": "trend_v1",
    "status": "running"
  },
  "timestamp": "2026-06-19T10:30:00Z"
}
```

---

**文档结束**
```
