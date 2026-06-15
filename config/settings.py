#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# config/settings.py
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    # TqSdk 配置
    TQ_USERNAME: str = ""
    TQ_PASSWORD: str = ""
    TQ_SIM_MODE: bool = True
    
    # miniQMT 配置
    XT_ACCOUNT_ID: str = ""
    XT_PASSWORD: str = ""
    
    # 数据库
    DB_PATH: str = Field("data/trading.db", env="DB_PATH")
    
    # 日志
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FILE: str = Field("log/trading.log", env="LOG_FILE")
    
    # 策略参数
    INITIAL_CAPITAL: float = Field(100000.0, env="INITIAL_CAPITAL")
    MAX_RISK_PER_TRADE: float = Field(0.05, env="MAX_RISK_PER_TRADE")
    STOP_LOSS_POINTS: int = Field(3, env="STOP_LOSS_POINTS")
    MAX_DAILY_TRADES: int = Field(5, env="MAX_DAILY_TRADES")
    MAX_DAILY_LOSS: float = Field(5000.0, env="MAX_DAILY_LOSS")
    SIGNAL_CONFIRMATION_BARS: int = Field(2, env="SIGNAL_CONFIRMATION_BARS")
    ORDER_TIMEOUT_SECONDS: int = Field(30, env="ORDER_TIMEOUT_SECONDS")
    MAX_RETRIES: int = Field(3, env="MAX_RETRIES")
    
    # 服务器
    SERVER_HOST: str = Field("0.0.0.0", env="SERVER_HOST")
    SERVER_PORT: int = Field(8000, env="SERVER_PORT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()