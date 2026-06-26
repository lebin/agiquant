#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/settings.py

"""
全局配置管理

使用 pydantic-settings 从 .env 文件加载配置。
所有配置项都有默认值，可以通过环境变量覆盖。

设计原则：
1. 不导入任何第三方数据源 SDK
2. 配置项与业务逻辑解耦
3. 敏感信息（如密码、Token）通过环境变量注入
"""

import os
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """
    系统配置类

    所有配置项通过环境变量或 .env 文件加载。
    优先级：环境变量 > .env 文件 > 默认值
    """

    # ==================== 掘金量化（MyQuant/gm）配置 ====================
    # GM_TOKEN: 掘金量化 API Token
    # 获取方式：登录掘金量化官网 -> 个人中心 -> API Token
    # 使用 token 认证，无需用户名和密码
    GM_TOKEN: str = Field(default="", env="GM_TOKEN")

    # ==================== TqSdk 配置 ====================
    TQ_USERNAME: str = ""          # 天勤账号
    TQ_PASSWORD: str = ""          # 天勤密码
    TQ_SIM_MODE: bool = True       # True=模拟盘, False=实盘

    # ==================== miniQMT 配置 ====================
    XT_ACCOUNT_ID: str = ""        # miniQMT 资金账号
    XT_PASSWORD: str = ""          # miniQMT 密码

    # ==================== AI 配置 ====================
    USE_AI_CONFIRM: bool = Field(default=False, env="USE_AI_CONFIRM")
    AI_MODEL_TYPE: str = Field(default="sklearn", env="AI_MODEL_TYPE")
    AI_CLASSIFIER_TYPE: str = Field(default="random_forest", env="AI_CLASSIFIER_TYPE")
    AI_MODEL_PATH: str = Field(default="", env="AI_MODEL_PATH")

    # ==================== 主加密密钥 ====================
    AITRADING_MASTER_KEY: str = Field(..., env="AITRADING_MASTER_KEY")
    AITRADING_ENCRYPTION_SALT: str = Field("aitrading_salt", env="AITRADING_ENCRYPTION_SALT")

    # ==================== 数据库配置 ====================
    DATABASE_URL: str = Field(default="sqlite:///data/trading.db", env="DATABASE_URL")
    DB_ECHO: bool = Field(default=False, env="DB_ECHO")
    DB_POOL_SIZE: int = Field(default=10, env="DB_POOL_SIZE")
    DB_MAX_OVERFLOW: int = Field(default=20, env="DB_MAX_OVERFLOW")

    # ==================== 日志配置 ====================
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FILE: str = Field(
        os.path.expanduser("~/dev/app/logs/trading.log"),
        env="LOG_FILE"
    )

    # ==================== 策略参数 ====================
    INITIAL_CAPITAL: float = Field(100000.0, env="INITIAL_CAPITAL")
    MAX_RISK_PER_TRADE: float = Field(0.05, env="MAX_RISK_PER_TRADE")
    STOP_LOSS_POINTS: int = Field(3, env="STOP_LOSS_POINTS")
    MAX_DAILY_TRADES: int = Field(5, env="MAX_DAILY_TRADES")
    MAX_DAILY_LOSS: float = Field(5000.0, env="MAX_DAILY_LOSS")
    SIGNAL_CONFIRMATION_BARS: int = Field(2, env="SIGNAL_CONFIRMATION_BARS")
    ORDER_TIMEOUT_SECONDS: int = Field(30, env="ORDER_TIMEOUT_SECONDS")
    MAX_RETRIES: int = Field(3, env="MAX_RETRIES")

    # ==================== 服务器配置 ====================
    SERVER_HOST: str = Field("0.0.0.0", env="SERVER_HOST")
    SERVER_PORT: int = Field(8000, env="SERVER_PORT")

    # ==================== 本地数据配置 ====================
    DATA_ROOT: str = Field(
        default=os.path.expanduser("~/dev/app/data/"),
        env="DATA_ROOT"
    )
    AUTO_SAVE_CSV: bool = Field(default=True, env="AUTO_SAVE_CSV")

    STRATEGY_PLUGIN_DIR: str = Field(
        default="src/strategies",
        env="STRATEGY_PLUGIN_DIR"
    )

    # ==================== 模拟数据源配置 ====================
    # 历史数据仿真开关（合规模式）
    # true: 对历史数据进行仿真加工（无法还原原始数据，满足合规要求）
    # false: 直接返回原始CSV数据（仅限开发测试环境使用）
    HISTORY_DATA_SIMULATION_ENABLED: bool = Field(
        default=True,
        env="HISTORY_DATA_SIMULATION_ENABLED"
    )

    # ==================== CTP 配置 ====================
    CTP_TD_ADDRESS: str = Field(default="", env="CTP_TD_ADDRESS")
    CTP_MD_ADDRESS: str = Field(default="", env="CTP_MD_ADDRESS")
    CTP_BROKER_ID: str = Field(default="", env="CTP_BROKER_ID")
    CTP_USER_ID: str = Field(default="", env="CTP_USER_ID")
    CTP_PASSWORD: str = Field(default="", env="CTP_PASSWORD")
    CTP_APP_ID: str = Field(default="", env="CTP_APP_ID")
    CTP_AUTH_CODE: str = Field(default="", env="CTP_AUTH_CODE")
    CTP_PRODUCT_NAME: str = Field(default="量化交易系统", env="CTP_PRODUCT_NAME")
    CTP_PRODUCT_INFO: str = Field(default="www.agiquant.com", env="CTP_PRODUCT_INFO")

    # ==================== 通知配置 ====================
    WECOM_WEBHOOK: str = Field(default="", env="WECOM_WEBHOOK")
    DINGTALK_WEBHOOK: str = Field(default="", env="DINGTALK_WEBHOOK")
    DINGTALK_SECRET: str = Field(default="", env="DINGTALK_SECRET")
    SMTP_HOST: str = Field(default="smtp.qq.com", env="SMTP_HOST")
    SMTP_PORT: int = Field(default=465, env="SMTP_PORT")
    SMTP_USERNAME: str = Field(default="", env="SMTP_USERNAME")
    SMTP_PASSWORD: str = Field(default="", env="SMTP_PASSWORD")
    SMTP_USE_SSL: bool = Field(default=True, env="SMTP_USE_SSL")

    # ==================== 老虎证券配置 ====================
    TIGER_ID: str = Field(default="", env="TIGER_ID")
    TIGER_PRIVATE_KEY: str = Field(default="", env="TIGER_PRIVATE_KEY")

    # ==================== JoinQuant 配置 ====================
    JQ_USERNAME: str = Field(default="", env="JQ_USERNAME")
    JQ_PASSWORD: str = Field(default="", env="JQ_PASSWORD")

    # ==================== RiceQuant 配置 ====================
    RQ_LICENSE_PATH: str = Field(default="", env="RQ_LICENSE_PATH")

    # ==================== Tushare 配置 ====================
    TUSHARE_TOKEN: str = Field(default="", env="TUSHARE_TOKEN")

    class Config:
        """Pydantic 配置"""
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # 忽略未定义的额外字段，避免警告


# 创建全局单例
settings = Settings()


# ============================================================
# ★ Admin 配置引用（独立配置文件）
# ============================================================
from .admin_settings import admin_settings

__all__ = ["settings", "admin_settings"]