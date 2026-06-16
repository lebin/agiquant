#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/security/encryption.py
"""
加密管理器 - AES-256-GCM 实现
"""

import os
import base64
import secrets
from typing import Optional, Union, Any
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from core.utils.logger import logger
from config.settings import settings


class EncryptionManager:
    """加密管理器 - AES-256-GCM"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self):
        """初始化加密管理器"""
        self.master_key = settings.AITRADING_MASTER_KEY
        if not self.master_key or self.master_key == "your_master_key_here":
            logger.warning("未设置 AITRADING_MASTER_KEY，使用默认密钥（不安全！）")
            self.master_key = "default_master_key_please_change_in_production"
        
        self.salt = settings.AITRADING_ENCRYPTION_SALT or "aitrading_salt"
        self._key = None
        self._derive_key()
    
    def _derive_key(self):
        """从主密钥派生 AES-256 密钥"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt.encode('utf-8'),
            iterations=100000,
        )
        self._key = kdf.derive(self.master_key.encode('utf-8'))
    
    def encrypt(self, plaintext: str) -> str:
        """加密字符串，返回 base64(nonce + ciphertext)"""
        if not plaintext:
            return ""
        
        try:
            aesgcm = AESGCM(self._key)
            nonce = os.urandom(12)
            ciphertext = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
            combined = nonce + ciphertext
            return base64.b64encode(combined).decode('utf-8')
        except Exception as e:
            logger.error(f"加密失败: {e}")
            raise ValueError(f"加密失败: {e}")
    
    def decrypt(self, encrypted: str) -> str:
        """解密字符串"""
        if not encrypted:
            return ""
        
        try:
            combined = base64.b64decode(encrypted.encode('utf-8'))
            nonce = combined[:12]
            ciphertext = combined[12:]
            aesgcm = AESGCM(self._key)
            plaintext = aesgcm.decrypt(nonce, ciphertext, None)
            return plaintext.decode('utf-8')
        except Exception as e:
            logger.error(f"解密失败: {e}")
            raise ValueError(f"解密失败: {e}")
    
    def encrypt_dict(self, data: dict) -> dict:
        """加密字典中所有字符串值"""
        result = {}
        for key, value in data.items():
            if isinstance(value, str) and value:
                result[key] = self.encrypt(value)
            elif isinstance(value, dict):
                result[key] = self.encrypt_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    self.encrypt_dict(item) if isinstance(item, dict) 
                    else self.encrypt(item) if isinstance(item, str) and item
                    else item
                    for item in value
                ]
            else:
                result[key] = value
        return result
    
    def decrypt_dict(self, data: dict) -> dict:
        """解密字典中所有字符串值"""
        result = {}
        for key, value in data.items():
            if isinstance(value, str) and value:
                try:
                    result[key] = self.decrypt(value)
                except ValueError:
                    result[key] = value
            elif isinstance(value, dict):
                result[key] = self.decrypt_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    self.decrypt_dict(item) if isinstance(item, dict)
                    else self.decrypt(item) if isinstance(item, str) and item
                    else item
                    for item in value
                ]
            else:
                result[key] = value
        return result
    
    def re_encrypt(self, old_encrypted: str, new_master_key: str) -> str:
        """使用新主密钥重新加密"""
        plaintext = self.decrypt(old_encrypted)
        old_master = self.master_key
        try:
            self.master_key = new_master_key
            self._derive_key()
            return self.encrypt(plaintext)
        finally:
            self.master_key = old_master
            self._derive_key()
    
    @staticmethod
    def generate_key() -> str:
        """生成随机主密钥"""
        return secrets.token_urlsafe(32)


# 创建全局单例
encryption_manager = EncryptionManager()