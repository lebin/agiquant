#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/settings.py

import os
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # ==================== TqSdk 配置 ====================
    TQ_USERNAME: str = ""
    TQ_PASSWORD: str = ""
    TQ_SIM_MODE: bool = True

    # ==================== miniQMT 配置 ====================
    XT_ACCOUNT_ID: str = ""
    XT_PASSWORD: str = ""

    # ==================== 主加密密钥 ====================
    AITRADING_MASTER_KEY: str = Field(..., env="AITRADING_MASTER_KEY")
    AITRADING_ENCRYPTION_SALT: str = Field("aitrading_salt", env="AITRADING_ENCRYPTION_SALT")

    # ==================== 数据库配置 ====================
    DATABASE_URL: str = Field(
        default="sqlite:///data/trading.db",
        env="DATABASE_URL"
    )
    DB_ECHO: bool = Field(default=False, env="DB_ECHO")
    DB_POOL_SIZE: int = Field(default=10, env="DB_POOL_SIZE")
    DB_MAX_OVERFLOW: int = Field(default=20, env="DB_MAX_OVERFLOW")

    # ==================== 日志配置 ====================
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FILE: str = Field(os.path.expanduser("~/dev/app/logs/trading.log"), env="LOG_FILE")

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
        default="src/core/strategy/plugins",
        env="STRATEGY_PLUGIN_DIR"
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

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 创建全局单例
settings = Settings()