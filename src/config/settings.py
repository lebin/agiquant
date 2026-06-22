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

    # ==================== 掘金量化 (MyQuant/gm) 配置 ====================
    # GM_TOKEN: 掘金量化 API Token
    # 获取方式：登录掘金量化官网 -> 个人中心 -> API Token
    # 使用 token 认证，无需用户名和密码
    GM_TOKEN: str = Field(default="", env="GM_TOKEN")

    # ==================== TqSdk 配置 ====================
    # 天勤量化配置，支持模拟盘和实盘
    TQ_USERNAME: str = ""          # 天勤账号
    TQ_PASSWORD: str = ""          # 天勤密码
    TQ_SIM_MODE: bool = True       # True=模拟盘, False=实盘

    # ==================== miniQMT 配置 ====================
    XT_ACCOUNT_ID: str = ""        # miniQMT 资金账号
    XT_PASSWORD: str = ""          # miniQMT 密码

    # ==================== AI 配置 ====================
    # USE_AI_CONFIRM: 是否使用 AI 模型确认信号
    USE_AI_CONFIRM: bool = Field(default=False, env="USE_AI_CONFIRM")

    # AI_MODEL_TYPE: 模型类型 (sklearn / lstm)
    AI_MODEL_TYPE: str = Field(default="sklearn", env="AI_MODEL_TYPE")

    # AI_CLASSIFIER_TYPE: sklearn 分类器类型
    # 可选值: random_forest, gradient_boosting, logistic
    AI_CLASSIFIER_TYPE: str = Field(default="random_forest", env="AI_CLASSIFIER_TYPE")

    # AI_MODEL_PATH: 预训练模型路径（可选）
    AI_MODEL_PATH: str = Field(default="", env="AI_MODEL_PATH")

    # ==================== 主加密密钥 ====================
    # 用于 AES-256-GCM 加密敏感数据（如第三方配置、账户密码）
    AITRADING_MASTER_KEY: str = Field(..., env="AITRADING_MASTER_KEY")
    AITRADING_ENCRYPTION_SALT: str = Field("aitrading_salt", env="AITRADING_ENCRYPTION_SALT")

    # ==================== 数据库配置 ====================
    # 支持 SQLite、MariaDB、PostgreSQL
    DATABASE_URL: str = Field(
        default="sqlite:///data/trading.db",
        env="DATABASE_URL"
    )
    DB_ECHO: bool = Field(default=False, env="DB_ECHO")          # 是否打印 SQL 日志
    DB_POOL_SIZE: int = Field(default=10, env="DB_POOL_SIZE")    # 连接池大小
    DB_MAX_OVERFLOW: int = Field(default=20, env="DB_MAX_OVERFLOW")  # 最大溢出连接数

    # ==================== 日志配置 ====================
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")              # 日志级别
    LOG_FILE: str = Field(
        os.path.expanduser("~/dev/app/logs/trading.log"),
        env="LOG_FILE"
    )

    # ==================== 策略参数 ====================
    INITIAL_CAPITAL: float = Field(100000.0, env="INITIAL_CAPITAL")  # 初始资金
    MAX_RISK_PER_TRADE: float = Field(0.05, env="MAX_RISK_PER_TRADE")  # 单笔最大风险（5%）
    STOP_LOSS_POINTS: int = Field(3, env="STOP_LOSS_POINTS")    # 止损点数
    MAX_DAILY_TRADES: int = Field(5, env="MAX_DAILY_TRADES")    # 日内最大交易次数
    MAX_DAILY_LOSS: float = Field(5000.0, env="MAX_DAILY_LOSS") # 日内最大亏损限额
    SIGNAL_CONFIRMATION_BARS: int = Field(2, env="SIGNAL_CONFIRMATION_BARS")  # 信号确认 K线数
    ORDER_TIMEOUT_SECONDS: int = Field(30, env="ORDER_TIMEOUT_SECONDS")       # 订单超时时间
    MAX_RETRIES: int = Field(3, env="MAX_RETRIES")               # 最大重试次数

    # ==================== 服务器配置 ====================
    SERVER_HOST: str = Field("0.0.0.0", env="SERVER_HOST")
    SERVER_PORT: int = Field(8000, env="SERVER_PORT")

    # ==================== 本地数据配置 ====================
    # DATA_ROOT: 数据存储根目录
    # 目录结构：{DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv
    DATA_ROOT: str = Field(
        default=os.path.expanduser("~/dev/app/data/"),
        env="DATA_ROOT"
    )
    AUTO_SAVE_CSV: bool = Field(default=True, env="AUTO_SAVE_CSV")

    # ★ STRATEGY_PLUGIN_DIR: 策略插件目录
    # 系统启动时会扫描此目录下的 Python 文件，自动加载策略插件
    # 策略与核心框架分离，便于用户自定义扩展
    STRATEGY_PLUGIN_DIR: str = Field(
        default="src/strategies",
        env="STRATEGY_PLUGIN_DIR"
    )

    # ==================== CTP 配置 ====================
    # CTP（综合交易平台）是期货交易的标准接口
    # 配置由期货公司提供，支持穿透式监管
    CTP_TD_ADDRESS: str = Field(default="", env="CTP_TD_ADDRESS")  # 交易前置地址
    CTP_MD_ADDRESS: str = Field(default="", env="CTP_MD_ADDRESS")  # 行情前置地址
    CTP_BROKER_ID: str = Field(default="", env="CTP_BROKER_ID")    # 经纪商代码
    CTP_USER_ID: str = Field(default="", env="CTP_USER_ID")        # 用户ID
    CTP_PASSWORD: str = Field(default="", env="CTP_PASSWORD")      # 密码
    CTP_APP_ID: str = Field(default="", env="CTP_APP_ID")          # 应用ID（穿透式监管）
    CTP_AUTH_CODE: str = Field(default="", env="CTP_AUTH_CODE")    # 认证码（穿透式监管）
    CTP_PRODUCT_NAME: str = Field(default="量化交易系统", env="CTP_PRODUCT_NAME")
    CTP_PRODUCT_INFO: str = Field(default="www.agiquant.com", env="CTP_PRODUCT_INFO")

    class Config:
        """Pydantic 配置"""
        env_file = ".env"
        env_file_encoding = "utf-8"


# 创建全局单例
settings = Settings()