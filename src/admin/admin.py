#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/admin.py

"""
Django Admin 注册 - 所有业务模型

功能说明：
1. 注册所有业务模型到 Django Admin 后台
2. 自定义每个模型的列表显示、筛选、搜索等
3. 审计日志为只读模式（不可增删改）

设计原则：
- 每个模型对应一个 Admin 类
- 使用 @admin.register 装饰器注册
- 审计日志只读（has_add/delete/change_permission 返回 False）
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import (
    StrategyInstance,
    Order,
    Trade,
    DailyEquity,
    Position,
    FundingAccount,
    BacktestTask,
    RiskRule,
    ThirdPartyConfig,
    Notification,
    NotificationConfig,
    AuditLog,
)


# ============================================================
# ★ 站点品牌配置（Django Admin 原生）
# ============================================================

# 站点标题（显示在浏览器标签栏）
admin.site.site_title = "AgiQuant 量化交易系统"

# 站点名称（显示在页面顶部品牌区域）
admin.site.site_header = "AgiQuant 量化交易管理后台"

# 首页索引标题（显示在首页）
admin.site.index_title = "AgiQuant 管理后台首页"


# ============================================================
# 用户管理（Django 原生）
# ============================================================

class CustomUserAdmin(UserAdmin):
    """
    自定义用户管理

    功能：
    - 显示用户关键字段
    - 支持按员工状态、活动状态筛选
    - 支持按用户名、邮箱搜索
    - 按加入时间倒序排列
    """
    list_display = (
        "username", "email", "first_name", "last_name",
        "is_staff", "is_active", "last_login"
    )
    list_filter = ("is_staff", "is_active", "is_superuser")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-date_joined",)


# 取消 Django 默认的 UserAdmin，注册自定义版本
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


# ============================================================
# 策略实例管理
# ============================================================

@admin.register(StrategyInstance)
class StrategyInstanceAdmin(admin.ModelAdmin):
    """
    策略实例管理

    功能：
    - 列表显示：ID、名称、策略代码、状态、初始资金、创建时间
    - 筛选：状态、策略代码
    - 搜索：名称、策略代码、描述
    - 只读：创建时间、更新时间（自动维护）
    """
    list_display = (
        "id", "name", "strategy_code", "status",
        "initial_capital", "created_at"
    )
    list_filter = ("status", "strategy_code")
    search_fields = ("name", "strategy_code", "description")
    readonly_fields = ("created_at", "updated_at")

    # 字段分组（便于管理）
    fieldsets = (
        ("基本信息", {"fields": ("name", "strategy_code", "description")}),
        ("交易配置", {"fields": ("symbols", "parameters", "initial_capital")}),
        ("状态", {"fields": ("status", "start_date", "end_date")}),
        ("审计", {"fields": ("user_id", "version", "created_at", "updated_at")}),
    )


# ============================================================
# 订单管理
# ============================================================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """
    订单管理

    功能：
    - 列表显示：订单号、品种、方向、数量、价格、状态、创建时间
    - 筛选：状态、方向、订单类型
    - 搜索：订单号、品种、账户ID
    - 只读：创建时间、更新时间
    """
    list_display = (
        "order_id", "symbol", "side", "quantity",
        "price", "status", "created_at"
    )
    list_filter = ("status", "side", "order_type")
    search_fields = ("order_id", "symbol", "account_id")
    readonly_fields = ("created_at", "updated_at")
    list_per_page = 50


# ============================================================
# 交易记录管理
# ============================================================

@admin.register(Trade)
class TradeAdmin(admin.ModelAdmin):
    """
    交易记录管理

    功能：
    - 列表显示：品种、方向、数量、价格、盈亏、时间
    - 筛选：方向、信号类型
    - 搜索：品种、策略ID
    """
    list_display = ("symbol", "side", "quantity", "price", "pnl", "timestamp")
    list_filter = ("side", "signal_type")
    search_fields = ("symbol", "strategy_id")
    list_per_page = 50


# ============================================================
# 每日权益管理
# ============================================================

@admin.register(DailyEquity)
class DailyEquityAdmin(admin.ModelAdmin):
    """
    每日权益管理

    功能：
    - 列表显示：日期、总权益、现金、持仓市值、日收益率
    - 筛选：日期
    - 搜索：日期
    """
    list_display = ("date", "total_equity", "cash", "market_value", "daily_return")
    list_filter = ("date",)
    search_fields = ("date",)


# ============================================================
# 持仓快照管理
# ============================================================

@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    """
    持仓快照管理

    功能：
    - 列表显示：品种、数量、均价、现价、浮动盈亏、时间
    - 筛选：时间
    - 搜索：品种
    """
    list_display = ("symbol", "qty", "avg_price", "current_price", "unrealized_pnl", "timestamp")
    list_filter = ("timestamp",)
    search_fields = ("symbol",)


# ============================================================
# 资金账户管理
# ============================================================

@admin.register(FundingAccount)
class FundingAccountAdmin(admin.ModelAdmin):
    """
    资金账户管理

    功能：
    - 列表显示：名称、券商、账户类型、状态、余额、创建时间
    - 筛选：状态、账户类型、券商
    - 搜索：名称、账号
    - 只读：创建时间、更新时间
    """
    list_display = ("name", "broker", "account_type", "status", "balance", "created_at")
    list_filter = ("status", "account_type", "broker")
    search_fields = ("name", "account_number")
    readonly_fields = ("created_at", "updated_at")


# ============================================================
# 回测任务管理
# ============================================================

@admin.register(BacktestTask)
class BacktestTaskAdmin(admin.ModelAdmin):
    """
    回测任务管理

    功能：
    - 列表显示：ID、品种、状态、初始资金、创建时间
    - 筛选：状态
    - 搜索：ID、品种
    - 只读：创建时间、更新时间
    """
    list_display = ("id", "symbol", "status", "initial_capital", "created_at")
    list_filter = ("status",)
    search_fields = ("id", "symbol")
    readonly_fields = ("created_at", "updated_at")


# ============================================================
# 风控规则管理
# ============================================================

@admin.register(RiskRule)
class RiskRuleAdmin(admin.ModelAdmin):
    """
    风控规则管理

    功能：
    - 列表显示：名称、类型、启用状态、优先级、创建时间
    - 筛选：类型、启用状态
    - 搜索：名称、描述
    - 列表可编辑：启用状态、优先级（快速修改）
    """
    list_display = ("name", "rule_type", "is_active", "priority", "created_at")
    list_filter = ("rule_type", "is_active")
    search_fields = ("name", "description")
    list_editable = ("is_active", "priority")


# ============================================================
# 第三方配置管理
# ============================================================

@admin.register(ThirdPartyConfig)
class ThirdPartyConfigAdmin(admin.ModelAdmin):
    """
    第三方配置管理

    功能：
    - 列表显示：服务类型、配置名称、启用状态、更新时间
    - 筛选：服务类型、启用状态
    - 搜索：服务类型、配置名称
    - 只读：创建时间、更新时间
    """
    list_display = ("source_type", "config_name", "is_active", "updated_at")
    list_filter = ("source_type", "is_active")
    search_fields = ("source_type", "config_name")
    readonly_fields = ("created_at", "updated_at")


# ============================================================
# 通知消息管理
# ============================================================

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """
    通知消息管理

    功能：
    - 列表显示：标题、类型、用户ID、已读状态、已发送状态、创建时间
    - 筛选：类型、已读状态、已发送状态
    - 搜索：标题、内容、用户ID
    - 只读：创建时间
    """
    list_display = ("title", "type", "user_id", "is_read", "is_sent", "created_at")
    list_filter = ("type", "is_read", "is_sent")
    search_fields = ("title", "content", "user_id")
    readonly_fields = ("created_at",)


# ============================================================
# 通知配置管理
# ============================================================

@admin.register(NotificationConfig)
class NotificationConfigAdmin(admin.ModelAdmin):
    """
    通知配置管理

    功能：
    - 列表显示：用户ID、各渠道启用状态、更新时间
    - 筛选：各渠道启用状态
    - 搜索：用户ID
    """
    list_display = ("user_id", "enable_inapp", "enable_wecom", "enable_dingtalk", "updated_at")
    list_filter = ("enable_inapp", "enable_wecom", "enable_dingtalk")
    search_fields = ("user_id",)


# ============================================================
# 审计日志管理（只读）
# ============================================================

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """
    审计日志管理（只读模式）

    功能：
    - 列表显示：用户ID、操作类型、资源类型、状态、创建时间
    - 筛选：操作类型、资源类型、状态
    - 搜索：用户ID、资源ID
    - 只读：所有字段不可编辑
    - 权限：禁止添加、修改、删除（只读）

    设计说明：
    - 审计日志是系统安全的重要组成部分，不可修改
    - 防止恶意篡改审计记录
    """
    list_display = ("user_id", "action", "resource", "status", "created_at")
    list_filter = ("action", "resource", "status")
    search_fields = ("user_id", "resource_id")
    readonly_fields = ("created_at",)

    # ============================================================
    # 权限控制（只读模式）
    # ============================================================

    def has_add_permission(self, request):
        """禁止添加审计日志"""
        return False

    def has_delete_permission(self, request, obj=None):
        """禁止删除审计日志"""
        return False

    def has_change_permission(self, request, obj=None):
        """禁止修改审计日志"""
        return False