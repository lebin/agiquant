#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/models.py

"""
Django ORM 模型定义 - 与 FastAPI 共用数据库表

功能说明：
1. 定义所有业务数据模型，与 FastAPI SQLAlchemy 表结构一致
2. 每个模型对应数据库中的一张表
3. 通过 db_table 指定表名，确保与 FastAPI 共用

设计原则：
- 模型定义与 FastAPI ORM 表结构完全一致
- 使用 db_table 明确指定表名
- 每个模型包含 verbose_name 便于 Admin 显示
- 实现 __str__ 方法便于 Admin 列表展示

表清单（16张表）：
1. StrategyInstance  - 策略实例表
2. Order            - 订单表
3. Trade            - 交易记录表
4. DailyEquity      - 每日权益表
5. Position         - 持仓快照表
6. FundingAccount   - 资金账户表
7. BacktestTask     - 回测任务表
8. RiskRule         - 风控规则表
9. ThirdPartyConfig - 第三方配置表
10. Notification    - 通知消息表
11. NotificationConfig - 通知配置表
12. AuditLog        - 审计日志表
"""

from django.db import models


# ============================================================
# 1. 策略实例表
# ============================================================

class StrategyInstance(models.Model):
    """
    策略实例模型

    对应数据库表: strategy_instances
    功能：存储用户创建的策略运行实例

    字段说明：
        id              : 自增主键
        name            : 实例名称（用户自定义）
        strategy_code   : 策略代码（如 s01_trend_follow）
        symbols         : 交易品种列表（逗号分隔的JSON或文本）
        parameters      : 策略参数（JSON格式）
        initial_capital : 初始资金
        start_date      : 回测开始日期
        end_date        : 回测结束日期
        status          : 状态（active/inactive）
        user_id         : 用户ID（多租户隔离）
        description     : 描述信息
        version         : 乐观锁版本号
        created_at      : 创建时间
        updated_at      : 更新时间
    """
    id = models.AutoField(primary_key=True, help_text="实例ID")
    name = models.CharField(max_length=200, help_text="实例名称")
    strategy_code = models.CharField(max_length=100, help_text="策略代码")
    symbols = models.TextField(blank=True, null=True, help_text="交易品种列表")
    parameters = models.TextField(blank=True, null=True, help_text="策略参数(JSON)")
    initial_capital = models.FloatField(default=100000.0, help_text="初始资金")
    start_date = models.DateField(blank=True, null=True, help_text="回测开始日期")
    end_date = models.DateField(blank=True, null=True, help_text="回测结束日期")
    status = models.CharField(max_length=20, default="inactive", help_text="状态")
    user_id = models.CharField(max_length=64, blank=True, null=True, help_text="用户ID")
    description = models.TextField(blank=True, null=True, help_text="描述")
    version = models.IntegerField(default=1, help_text="乐观锁版本号")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "strategy_instances"
        verbose_name = "策略实例"
        verbose_name_plural = "策略实例"

    def __str__(self):
        return f"{self.name} ({self.strategy_code})"


# ============================================================
# 2. 订单表
# ============================================================

class Order(models.Model):
    """
    订单模型

    对应数据库表: orders
    功能：存储所有交易订单记录

    字段说明：
        id              : 自增主键
        order_id        : 订单号（唯一）
        account_id      : 账户ID
        account_type    : 账户类型（sim/real）
        symbol          : 品种代码
        side            : 买卖方向（buy/sell）
        order_type      : 订单类型（limit/market/stop）
        quantity        : 委托数量
        price           : 委托价格
        stop_price      : 止损价格
        status          : 订单状态（pending/partial/filled/cancelled/rejected）
        filled_quantity : 已成交数量
        filled_price    : 成交均价
        commission      : 手续费
        user_id         : 用户ID（多租户隔离）
        order_ref       : 外部订单引用号
        strategy_id     : 策略ID
        created_at      : 创建时间
        updated_at      : 更新时间
    """
    id = models.AutoField(primary_key=True, help_text="订单ID")
    order_id = models.CharField(max_length=64, unique=True, help_text="订单号")
    account_id = models.CharField(max_length=64, help_text="账户ID")
    account_type = models.CharField(max_length=16, help_text="账户类型")
    symbol = models.CharField(max_length=32, help_text="品种代码")
    side = models.CharField(max_length=8, help_text="买卖方向")
    order_type = models.CharField(max_length=16, help_text="订单类型")
    quantity = models.FloatField(help_text="委托数量")
    price = models.FloatField(blank=True, null=True, help_text="委托价格")
    stop_price = models.FloatField(blank=True, null=True, help_text="止损价格")
    status = models.CharField(max_length=16, help_text="订单状态")
    filled_quantity = models.FloatField(default=0, help_text="已成交数量")
    filled_price = models.FloatField(default=0, help_text="成交均价")
    commission = models.FloatField(default=0, help_text="手续费")
    user_id = models.CharField(max_length=64, blank=True, null=True, help_text="用户ID")
    order_ref = models.CharField(max_length=64, blank=True, null=True, help_text="外部订单号")
    strategy_id = models.CharField(max_length=64, blank=True, null=True, help_text="策略ID")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "orders"
        verbose_name = "订单"
        verbose_name_plural = "订单"

    def __str__(self):
        return f"{self.order_id} - {self.symbol}"


# ============================================================
# 3. 交易记录表
# ============================================================

class Trade(models.Model):
    """
    交易记录模型

    对应数据库表: trades
    功能：存储每笔成交的详细记录

    字段说明：
        id          : 自增主键
        timestamp   : 成交时间
        symbol      : 品种代码
        side        : 买卖方向
        quantity    : 成交数量
        price       : 成交价格
        commission  : 手续费
        pnl         : 盈亏（平仓时填写）
        strategy_id : 策略ID
        signal_type : 信号类型
        order_ref   : 订单引用号
    """
    id = models.AutoField(primary_key=True, help_text="交易记录ID")
    timestamp = models.DateTimeField(help_text="成交时间")
    symbol = models.CharField(max_length=32, help_text="品种代码")
    side = models.CharField(max_length=8, help_text="买卖方向")
    quantity = models.FloatField(help_text="成交数量")
    price = models.FloatField(help_text="成交价格")
    commission = models.FloatField(default=0, help_text="手续费")
    pnl = models.FloatField(default=0, help_text="盈亏")
    strategy_id = models.CharField(max_length=64, blank=True, null=True, help_text="策略ID")
    signal_type = models.CharField(max_length=32, blank=True, null=True, help_text="信号类型")
    order_ref = models.CharField(max_length=64, blank=True, null=True, help_text="订单引用号")

    class Meta:
        db_table = "trades"
        verbose_name = "交易记录"
        verbose_name_plural = "交易记录"


# ============================================================
# 4. 每日权益表
# ============================================================

class DailyEquity(models.Model):
    """
    每日权益模型

    对应数据库表: daily_equity
    功能：存储每日投资组合权益快照

    字段说明：
        id              : 自增主键
        date            : 交易日期（唯一）
        total_equity    : 总权益（现金+持仓市值）
        cash            : 可用现金
        market_value    : 持仓市值
        unrealized_pnl  : 浮动盈亏
        realized_pnl    : 已实现盈亏
        daily_return    : 日收益率
    """
    id = models.AutoField(primary_key=True, help_text="权益记录ID")
    date = models.CharField(max_length=16, unique=True, help_text="交易日期")
    total_equity = models.FloatField(help_text="总权益")
    cash = models.FloatField(help_text="可用现金")
    market_value = models.FloatField(help_text="持仓市值")
    unrealized_pnl = models.FloatField(help_text="浮动盈亏")
    realized_pnl = models.FloatField(help_text="已实现盈亏")
    daily_return = models.FloatField(default=0, help_text="日收益率")

    class Meta:
        db_table = "daily_equity"
        verbose_name = "每日权益"
        verbose_name_plural = "每日权益"


# ============================================================
# 5. 持仓快照表
# ============================================================

class Position(models.Model):
    """
    持仓快照模型

    对应数据库表: positions
    功能：存储每个品种的持仓快照

    字段说明：
        id              : 自增主键
        timestamp       : 快照时间
        symbol          : 品种代码
        qty             : 持仓数量（正=多头，负=空头）
        avg_price       : 持仓均价
        current_price   : 当前市价
        unrealized_pnl  : 浮动盈亏
    """
    id = models.AutoField(primary_key=True, help_text="持仓记录ID")
    timestamp = models.DateTimeField(help_text="快照时间")
    symbol = models.CharField(max_length=32, help_text="品种代码")
    qty = models.FloatField(help_text="持仓数量")
    avg_price = models.FloatField(help_text="持仓均价")
    current_price = models.FloatField(help_text="当前市价")
    unrealized_pnl = models.FloatField(help_text="浮动盈亏")

    class Meta:
        db_table = "positions"
        verbose_name = "持仓快照"
        verbose_name_plural = "持仓快照"


# ============================================================
# 6. 资金账户表
# ============================================================

class FundingAccount(models.Model):
    """
    资金账户模型

    对应数据库表: funding_accounts
    功能：存储用户的资金账户信息

    字段说明：
        id                      : 账户ID（主键）
        name                    : 账户名称
        account_type            : 账户类型（stock/futures/option/crypto）
        broker                  : 券商/交易所
        account_number          : 资金账号（明文）
        encrypted_password      : 加密登录密码（AES-256-GCM）
        encrypted_trade_password: 加密交易密码（AES-256-GCM）
        user_id                 : 用户ID（多租户隔离）
        status                  : 状态（active/inactive/error）
        balance                 : 总资产
        available               : 可用资金
        frozen                  : 冻结资金
        margin_used             : 已用保证金
        last_connection         : 最后连接时间
        created_at              : 创建时间
        updated_at              : 更新时间
    """
    id = models.CharField(max_length=64, primary_key=True, help_text="账户ID")
    name = models.CharField(max_length=64, help_text="账户名称")
    account_type = models.CharField(max_length=16, help_text="账户类型")
    broker = models.CharField(max_length=32, help_text="券商/交易所")
    account_number = models.CharField(max_length=32, blank=True, null=True, help_text="资金账号")
    encrypted_password = models.TextField(blank=True, null=True, help_text="加密登录密码")
    encrypted_trade_password = models.TextField(blank=True, null=True, help_text="加密交易密码")
    user_id = models.CharField(max_length=64, blank=True, null=True, help_text="用户ID")
    status = models.CharField(max_length=16, default="active", help_text="状态")
    balance = models.FloatField(default=0, help_text="总资产")
    available = models.FloatField(default=0, help_text="可用资金")
    frozen = models.FloatField(default=0, help_text="冻结资金")
    margin_used = models.FloatField(default=0, help_text="已用保证金")
    last_connection = models.DateTimeField(blank=True, null=True, help_text="最后连接时间")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "funding_accounts"
        verbose_name = "资金账户"
        verbose_name_plural = "资金账户"

    def __str__(self):
        return f"{self.name} ({self.broker})"


# ============================================================
# 7. 回测任务表
# ============================================================

class BacktestTask(models.Model):
    """
    回测任务模型

    对应数据库表: backtest_tasks
    功能：存储回测任务记录

    字段说明：
        id              : 任务ID（主键）
        instance_id     : 策略实例ID
        user_id         : 用户ID（多租户隔离）
        symbol          : 品种代码
        start_date      : 回测开始日期
        end_date        : 回测结束日期
        initial_capital : 初始资金
        commission_rate : 手续费率
        slippage        : 滑点
        status          : 状态（pending/running/completed/failed）
        result          : 回测结果（JSON）
        created_at      : 创建时间
        updated_at      : 更新时间
    """
    id = models.CharField(max_length=64, primary_key=True, help_text="任务ID")
    instance_id = models.IntegerField(blank=True, null=True, help_text="策略实例ID")
    user_id = models.CharField(max_length=64, blank=True, null=True, help_text="用户ID")
    symbol = models.CharField(max_length=32, blank=True, null=True, help_text="品种代码")
    start_date = models.DateField(blank=True, null=True, help_text="回测开始日期")
    end_date = models.DateField(blank=True, null=True, help_text="回测结束日期")
    initial_capital = models.FloatField(blank=True, null=True, help_text="初始资金")
    commission_rate = models.FloatField(blank=True, null=True, help_text="手续费率")
    slippage = models.FloatField(blank=True, null=True, help_text="滑点")
    status = models.CharField(max_length=20, default="pending", help_text="状态")
    result = models.TextField(blank=True, null=True, help_text="回测结果(JSON)")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "backtest_tasks"
        verbose_name = "回测任务"
        verbose_name_plural = "回测任务"


# ============================================================
# 8. 风控规则表
# ============================================================

class RiskRule(models.Model):
    """
    风控规则模型

    对应数据库表: risk_rules
    功能：存储风控规则配置

    字段说明：
        id          : 自增主键
        name        : 规则名称
        rule_type   : 规则类型（position_limit/max_order_value/daily_max_loss/等）
        parameters  : 规则参数（JSON）
        is_active   : 是否启用
        priority    : 优先级
        user_id     : 用户ID（多租户隔离）
        description : 描述
        version     : 乐观锁版本号
        created_at  : 创建时间
        updated_at  : 更新时间
    """
    id = models.AutoField(primary_key=True, help_text="规则ID")
    name = models.CharField(max_length=200, help_text="规则名称")
    rule_type = models.CharField(max_length=50, help_text="规则类型")
    parameters = models.TextField(blank=True, null=True, help_text="规则参数(JSON)")
    is_active = models.BooleanField(default=True, help_text="是否启用")
    priority = models.IntegerField(default=0, help_text="优先级")
    user_id = models.CharField(max_length=64, blank=True, null=True, help_text="用户ID")
    description = models.TextField(blank=True, null=True, help_text="描述")
    version = models.IntegerField(default=1, help_text="乐观锁版本号")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "risk_rules"
        verbose_name = "风控规则"
        verbose_name_plural = "风控规则"

    def __str__(self):
        return f"{self.name} ({self.rule_type})"


# ============================================================
# 9. 第三方配置表
# ============================================================

class ThirdPartyConfig(models.Model):
    """
    第三方配置模型

    对应数据库表: third_party_config
    功能：存储第三方服务配置（加密存储）

    字段说明：
        id          : 自增主键
        source_type : 服务类型（tushare/tqsdk/ctp/wecom等）
        config_name : 配置名称
        config_data : 加密配置数据（AES-256-GCM）
        auth_type   : 认证类型（token/username+password/api_key等）
        is_default  : 是否默认配置
        is_active   : 是否启用
        created_at  : 创建时间
        updated_at  : 更新时间
    """
    id = models.AutoField(primary_key=True, help_text="配置ID")
    source_type = models.CharField(max_length=32, help_text="服务类型")
    config_name = models.CharField(max_length=32, help_text="配置名称")
    config_data = models.TextField(help_text="加密配置数据")
    auth_type = models.CharField(max_length=32, default="custom", help_text="认证类型")
    is_default = models.IntegerField(default=0, help_text="是否默认")
    is_active = models.IntegerField(default=1, help_text="是否启用")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "third_party_config"
        verbose_name = "第三方配置"
        verbose_name_plural = "第三方配置"
        unique_together = [["source_type", "config_name"]]


# ============================================================
# 10. 通知消息表
# ============================================================

class Notification(models.Model):
    """
    通知消息模型

    对应数据库表: notifications
    功能：存储系统通知消息

    字段说明：
        id          : 通知ID（主键）
        user_id     : 接收用户ID
        type        : 通知类型（system/trade/risk/strategy/report）
        channel     : 渠道（inapp/wecom/dingtalk/email/sms）
        title       : 标题
        content     : 内容
        link        : 跳转链接
        is_read     : 是否已读
        is_sent     : 是否已发送
        sent_at     : 发送时间
        read_at     : 阅读时间
        created_at  : 创建时间
    """
    id = models.CharField(max_length=64, primary_key=True, help_text="通知ID")
    user_id = models.CharField(max_length=64, help_text="接收用户ID")
    type = models.CharField(max_length=30, help_text="通知类型")
    channel = models.CharField(max_length=20, default="inapp", help_text="渠道")
    title = models.CharField(max_length=200, help_text="标题")
    content = models.TextField(help_text="内容")
    link = models.CharField(max_length=500, blank=True, null=True, help_text="跳转链接")
    is_read = models.BooleanField(default=False, help_text="是否已读")
    is_sent = models.BooleanField(default=False, help_text="是否已发送")
    sent_at = models.DateTimeField(blank=True, null=True, help_text="发送时间")
    read_at = models.DateTimeField(blank=True, null=True, help_text="阅读时间")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")

    class Meta:
        db_table = "notifications"
        verbose_name = "通知消息"
        verbose_name_plural = "通知消息"


# ============================================================
# 11. 通知配置表
# ============================================================

class NotificationConfig(models.Model):
    """
    通知配置模型

    对应数据库表: notification_configs
    功能：存储用户的通知渠道和事件订阅配置

    字段说明：
        id                      : 自增主键
        user_id                 : 用户ID（唯一）
        enable_inapp            : 启用站内通知
        enable_wecom            : 启用企业微信
        wecom_webhook           : 企业微信Webhook
        enable_dingtalk         : 启用钉钉
        dingtalk_webhook        : 钉钉Webhook
        enable_email            : 启用邮件
        email_address           : 邮箱地址
        enable_sms              : 启用短信
        phone_number            : 手机号
        notify_trade_filled     : 订单成交通知
        notify_trade_cancelled  : 订单撤销通知
        notify_risk_triggered   : 风控触发通知
        notify_strategy_start   : 策略启动通知
        notify_strategy_stop    : 策略停止通知
        notify_system_alert     : 系统告警通知
        notify_daily_report     : 每日报告推送
        updated_at              : 更新时间
    """
    id = models.AutoField(primary_key=True, help_text="配置ID")
    user_id = models.CharField(max_length=64, unique=True, help_text="用户ID")
    enable_inapp = models.BooleanField(default=True, help_text="启用站内通知")
    enable_wecom = models.BooleanField(default=False, help_text="启用企业微信")
    wecom_webhook = models.CharField(max_length=500, blank=True, null=True, help_text="企业微信Webhook")
    enable_dingtalk = models.BooleanField(default=False, help_text="启用钉钉")
    dingtalk_webhook = models.CharField(max_length=500, blank=True, null=True, help_text="钉钉Webhook")
    enable_email = models.BooleanField(default=False, help_text="启用邮件")
    email_address = models.CharField(max_length=200, blank=True, null=True, help_text="邮箱地址")
    enable_sms = models.BooleanField(default=False, help_text="启用短信")
    phone_number = models.CharField(max_length=20, blank=True, null=True, help_text="手机号")
    notify_trade_filled = models.BooleanField(default=True, help_text="订单成交通知")
    notify_trade_cancelled = models.BooleanField(default=True, help_text="订单撤销通知")
    notify_risk_triggered = models.BooleanField(default=True, help_text="风控触发通知")
    notify_strategy_start = models.BooleanField(default=True, help_text="策略启动通知")
    notify_strategy_stop = models.BooleanField(default=True, help_text="策略停止通知")
    notify_system_alert = models.BooleanField(default=True, help_text="系统告警通知")
    notify_daily_report = models.BooleanField(default=False, help_text="每日报告推送")
    updated_at = models.DateTimeField(auto_now=True, help_text="更新时间")

    class Meta:
        db_table = "notification_configs"
        verbose_name = "通知配置"
        verbose_name_plural = "通知配置"


# ============================================================
# 12. 审计日志表
# ============================================================

class AuditLog(models.Model):
    """
    审计日志模型

    对应数据库表: audit_logs
    功能：存储所有用户操作日志

    字段说明：
        id            : 自增主键
        user_id       : 操作用户ID
        action        : 操作类型（login/logout/order_create/等）
        resource      : 资源类型（order/strategy/account/等）
        resource_id   : 资源ID
        details       : 操作详情（JSON）
        ip_address    : 客户端IP
        user_agent    : 客户端User-Agent
        status        : 状态（success/failure）
        error_message : 错误信息
        created_at    : 创建时间
    """
    id = models.AutoField(primary_key=True, help_text="日志ID")
    user_id = models.CharField(max_length=64, help_text="操作用户ID")
    action = models.CharField(max_length=50, help_text="操作类型")
    resource = models.CharField(max_length=50, help_text="资源类型")
    resource_id = models.CharField(max_length=64, blank=True, null=True, help_text="资源ID")
    details = models.TextField(blank=True, null=True, help_text="操作详情(JSON)")
    ip_address = models.CharField(max_length=45, blank=True, null=True, help_text="客户端IP")
    user_agent = models.TextField(blank=True, null=True, help_text="客户端User-Agent")
    status = models.CharField(max_length=20, default="success", help_text="状态")
    error_message = models.TextField(blank=True, null=True, help_text="错误信息")
    created_at = models.DateTimeField(auto_now_add=True, help_text="创建时间")

    class Meta:
        db_table = "audit_logs"
        verbose_name = "审计日志"
        verbose_name_plural = "审计日志"