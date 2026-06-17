#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
第三方服务配置管理器
"""

import json
from typing import Dict, List, Optional
from core.security.encryption import EncryptionManager
from core.storage.database import Database
from core.utils.logger import logger

class ThirdPartyConfigManager:
    """第三方服务配置管理器"""
    
    def __init__(self):
        self.db = Database()
        self.enc = EncryptionManager()
        
    def save_config(self, source_type: str, config_name: str, config_data: Dict) -> bool:
        """保存第三方服务配置"""
        if 'auth_type' not in config_data:
            raise ValueError("config_data 必须包含 auth_type 字段")
            
        encrypted = self.enc.encrypt(json.dumps(config_data))
        self.db.execute("""
            INSERT OR REPLACE INTO third_party_config
            (source_type, config_name, config_data, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """, (source_type, config_name, encrypted))
        logger.info(f"第三方配置已保存: {source_type}/{config_name}")
        return True
        
    def get_config(self, source_type: str, config_name: str) -> Optional[Dict]:
        """获取配置（解密后）"""
        row = self.db.fetch_one("""
            SELECT config_data FROM third_party_config
            WHERE source_type = ? AND config_name = ? AND is_active = 1
        """, (source_type, config_name))
        if not row:
            return None
        decrypted = self.enc.decrypt(row['config_data'])
        return json.loads(decrypted)
        
    def list_configs(self, source_type: Optional[str] = None) -> List[Dict]:
        """列出配置"""
        if source_type:
            rows = self.db.fetch_all("""
                SELECT source_type, config_name, is_active, updated_at
                FROM third_party_config
                WHERE source_type = ? AND is_active = 1
                ORDER BY updated_at DESC
            """, (source_type,))
        else:
            rows = self.db.fetch_all("""
                SELECT source_type, config_name, is_active, updated_at
                FROM third_party_config
                WHERE is_active = 1
                ORDER BY source_type, updated_at DESC
            """)
        return rows