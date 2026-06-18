#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/init_third_party_configs.py

"""
第三方服务配置初始化脚本
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.storage.database import Database
from src.core.utils.logger import logger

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
    "tushare": {
        "auth_type": "token",
        "token": "YOUR_TUSHARE_TOKEN"
    },
    "futu": {
        "auth_type": "host+port",
        "host": "127.0.0.1",
        "port": 11111,
        "trd_market": "HK"
    },
    "tiger": {
        "auth_type": "id+private_key",
        "tiger_id": "YOUR_TIGER_ID",
        "private_key": "YOUR_RSA_PRIVATE_KEY"
    },
    "ib": {
        "auth_type": "host+port+client_id",
        "host": "127.0.0.1",
        "port": 7497,
        "client_id": 1
    }
}


def init_third_party_configs():
    """初始化第三方服务配置"""
    db = Database()

    for source_type, template in DEFAULT_CONFIG_TEMPLATES.items():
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