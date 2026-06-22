#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/security/encryption.py

"""
加密管理器 - AES-256-GCM

功能：
1. 字符串加密/解密（AES-256-GCM）
2. 字典整体加密/解密（递归处理所有字符串）
3. 主密钥派生（PBKDF2）
4. 生成随机主密钥

设计原则：
- 使用 AES-256-GCM 认证加密
- 密钥从环境变量读取（AITRADING_MASTER_KEY）
- 支持盐值配置
- 不依赖任何第三方数据源 SDK
"""

import os
import base64
import secrets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from src.core.utils.logger import logger
from src.config.settings import settings


class EncryptionManager:
    """
    加密管理器 - AES-256-GCM

    单例模式，确保全局使用同一个密钥。
    """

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
        """
        从主密钥派生 AES-256 密钥

        使用 PBKDF2-HMAC-SHA256 进行密钥派生：
        - 迭代次数：100000
        - 输出长度：32 字节（256 位）
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt.encode('utf-8'),
            iterations=100000,
        )
        self._key = kdf.derive(self.master_key.encode('utf-8'))

    def encrypt(self, plaintext: str) -> str:
        """
        加密字符串

        格式：base64(nonce + ciphertext)
        其中 nonce 为 12 字节，ciphertext 包含认证标签（16 字节）

        Args:
            plaintext: 明文字符串

        Returns:
            base64 编码的加密数据

        Raises:
            ValueError: 加密失败
        """
        if not plaintext:
            return ""

        try:
            aesgcm = AESGCM(self._key)
            # 生成 12 字节随机 nonce（GCM 推荐）
            nonce = os.urandom(12)
            ciphertext = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
            combined = nonce + ciphertext
            return base64.b64encode(combined).decode('utf-8')
        except Exception as e:
            logger.error(f"加密失败: {e}")
            raise ValueError(f"加密失败: {e}")

    def decrypt(self, encrypted: str) -> str:
        """
        解密字符串

        Args:
            encrypted: base64 编码的加密数据

        Returns:
            明文字符串

        Raises:
            ValueError: 解密失败
        """
        if not encrypted:
            return ""

        try:
            combined = base64.b64decode(encrypted.encode('utf-8'))
            nonce = combined[:12]      # 前 12 字节为 nonce
            ciphertext = combined[12:]  # 剩余为 ciphertext + 认证标签
            aesgcm = AESGCM(self._key)
            plaintext = aesgcm.decrypt(nonce, ciphertext, None)
            return plaintext.decode('utf-8')
        except Exception as e:
            logger.error(f"解密失败: {e}")
            raise ValueError(f"解密失败: {e}")

    def encrypt_dict(self, data: dict) -> dict:
        """
        加密字典中所有字符串值（递归）

        Args:
            data: 原始字典

        Returns:
            加密后的字典（字符串值被加密）
        """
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
        """
        解密字典中所有字符串值（递归）

        Args:
            data: 加密后的字典

        Returns:
            解密后的字典
        """
        result = {}
        for key, value in data.items():
            if isinstance(value, str) and value:
                try:
                    result[key] = self.decrypt(value)
                except ValueError:
                    # 解密失败时保留原值（可能本身就是明文）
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
        """
        使用新主密钥重新加密

        用于密钥轮换场景。

        Args:
            old_encrypted: 旧密钥加密的数据
            new_master_key: 新主密钥

        Returns:
            新密钥加密的数据
        """
        plaintext = self.decrypt(old_encrypted)
        old_master = self.master_key

        try:
            self.master_key = new_master_key
            self._derive_key()
            return self.encrypt(plaintext)
        finally:
            # 恢复旧密钥
            self.master_key = old_master
            self._derive_key()

    @staticmethod
    def generate_key() -> str:
        """
        生成随机主密钥

        Returns:
            32 字节的 URL-safe base64 字符串
        """
        return secrets.token_urlsafe(32)


# 创建全局单例
encryption_manager = EncryptionManager()