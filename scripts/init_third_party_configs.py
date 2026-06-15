#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
第三方服务配置初始化脚本
首次运行时执行，预置所有支持的服务类型配置模板
"""

import json
from pathlib import Path
from core.storage.database import Database
from core.utils.logger import logger

# 预定义配置模板（占位符字段）
DEFAULT_CONFIG_TEMPLATES = {
    "tqsdk": {
        "auth_type": "username+password",
        "username": "YOUR_TQ_USERNAME",
        "password": "YOUR_TQ_PASSWORD",
        "sim_mode": True
    },
    "xtquant": {
        "auth_type": "account+password",
        "account_id": "YOUR_XT_ACCOUNT_ID",
        "password": "YOUR_XT_PASSWORD"
    },
    "myquant": {
        "auth_type": "username+password",
        "username": "YOUR_MYQUANT_USERNAME",
        "password": "YOUR_MYQUANT_PASSWORD",
        "account_id": "YOUR_MYQUANT_ACCOUNT_ID"
    },
    "joinquant": {
        "auth_type": "username+password",
        "username": "YOUR_JQ_USERNAME",
        "password": "YOUR_JQ_PASSWORD"
    },
    "ricequant": {
        "auth_type": "license",
        "license_path": "/path/to/ricequant/license"
    },
    "tushare": {
        "auth_type": "token",
        "token": "YOUR_TUSHARE_TOKEN"
    },
    "tickflow": {
        "auth_type": "api_key",
        "api_key": "YOUR_API_KEY_OR_LEAVE_EMPTY"
    },
    "tiger": {
        "auth_type": "id+private_key",
        "tiger_id": "YOUR_TIGER_ID",
        "private_key": "YOUR_RSA_PRIVATE_KEY",
        "server_host": "api.tigerbrokers.com",
        "server_port": 443,
        "account": "YOUR_ACCOUNT_ID"
    },
    "futu": {
        "auth_type": "host+port",
        "host": "127.0.0.1",
        "port": 11111,
        "trd_market": "HK"
    },
    "ib": {
        "auth_type": "host+port+client_id",
        "host": "127.0.0.1",
        "port": 7497,
        "client_id": 1,
        "account": "YOUR_IB_ACCOUNT"
    },
    "ctp": {
        "auth_type": "user_id+password+broker_id",
        "user_id": "YOUR_CTP_USER_ID",
        "password": "YOUR_CTP_PASSWORD",
        "broker_id": "YOUR_CTP_BROKER_ID",
        "td_address": "180.168.146.187:10100",
        "md_address": "180.168.146.187:10110",
        "app_id": "YOUR_APP_ID",
        "auth_code": "YOUR_AUTH_CODE"
    },
    "oes": {
        "auth_type": "host+port+user_id+password",
        "host": "127.0.0.1",
        "port": 9000,
        "user_id": "YOUR_OES_USER_ID",
        "password": "YOUR_OES_PASSWORD",
        "account_id": "YOUR_OES_ACCOUNT_ID"
    },
    "wechat": {
        "auth_type": "appid+secret",
        "appid": "YOUR_WECHAT_APPID",
        "secret": "YOUR_WECHAT_SECRET"
    },
    "alipay": {
        "auth_type": "appid+private_key",
        "appid": "YOUR_ALIPAY_APPID",
        "private_key": "YOUR_ALIPAY_PRIVATE_KEY"
    },
    "toutiao": {
        "auth_type": "appid+secret",
        "appid": "YOUR_TOUTIAO_APPID",
        "secret": "YOUR_TOUTIAO_SECRET"
    },
    "lark": {
        "auth_type": "appid+secret",
        "appid": "YOUR_LARK_APPID",
        "secret": "YOUR_LARK_SECRET"
    }
}

def init_third_party_configs():
    """初始化第三方服务配置"""
    db = Database()
    
    for source_type, template in DEFAULT_CONFIG_TEMPLATES.items():
        # 检查是否已存在配置
        exists = db.fetch_one(
            "SELECT 1 FROM third_party_config WHERE source_type = ? AND config_name = 'default'",
            (source_type,)
        )
        
        if not exists:
            db.execute("""
                INSERT INTO third_party_config 
                (source_type, config_name, config_data, is_default, is_active)
                VALUES (?, 'default', ?, 1, 1)
            """, (source_type, json.dumps(template)))
            logger.info(f"初始化第三方配置: {source_type}")
    
    logger.info("所有第三方服务配置已初始化完成")

if __name__ == "__main__":
    init_third_party_configs()