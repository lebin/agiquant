#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_security.py

"""
安全模块单元测试

覆盖功能：
1. AES-256-GCM加密/解密
2. 密钥派生（PBKDF2）
3. 字典整体加密/解密
4. 加密失败处理
5. 密钥轮换
"""

import pytest
import json
from src.core.security.encryption import EncryptionManager


class TestSecurity:
    """安全模块测试"""

    def setup_method(self):
        """每个测试前重置加密管理器"""
        self.enc = EncryptionManager()
        # 使用测试密钥
        self.enc.master_key = "test_master_key_32_bytes_for_testing"
        self.enc._derive_key()

    def test_aes_encryption_decryption(self):
        """测试: AES-256-GCM加密解密往返"""
        plaintext = "Hello, AgiQuant!"
        encrypted = self.enc.encrypt(plaintext)
        decrypted = self.enc.decrypt(encrypted)

        assert encrypted != plaintext, "加密后应与原文不同"
        assert decrypted == plaintext, "解密后应与原文相同"
        assert isinstance(encrypted, str), "加密结果应为字符串"
        assert len(encrypted) > len(plaintext), "加密后长度应增加"

    def test_encrypt_empty_string(self):
        """测试: 加密空字符串"""
        result = self.enc.encrypt("")
        assert result == "", "空字符串加密后应为空"

    def test_decrypt_empty_string(self):
        """测试: 解密空字符串"""
        result = self.enc.decrypt("")
        assert result == "", "空字符串解密后应为空"

    def test_encrypt_decrypt_special_characters(self):
        """测试: 加密解密特殊字符"""
        plaintext = "中文测试 !@#$%^&*()_+"
        encrypted = self.enc.encrypt(plaintext)
        decrypted = self.enc.decrypt(encrypted)
        assert decrypted == plaintext, "特殊字符应正确加密解密"

    def test_encrypt_dict(self):
        """测试: 字典整体加密"""
        data = {
            "username": "testuser",
            "password": "secret123",
            "api_key": "abc123xyz",
            "nested": {"token": "xyz789"}
        }
        encrypted = self.enc.encrypt_dict(data)

        assert encrypted["username"] != "testuser", "字符串值应被加密"
        assert encrypted["password"] != "secret123", "密码应被加密"
        assert encrypted["nested"]["token"] != "xyz789", "嵌套字典值应被加密"
        # 非字符串值应保持不变
        assert "nested" in encrypted, "嵌套结构应保留"

    def test_decrypt_dict(self):
        """测试: 字典整体解密"""
        original = {"key": "secret_value", "number": 123}
        encrypted = self.enc.encrypt_dict(original)
        decrypted = self.enc.decrypt_dict(encrypted)

        assert decrypted["key"] == "secret_value", "解密后应恢复原文"
        assert decrypted["number"] == 123, "非字符串值应保持不变"

    def test_decrypt_failure(self):
        """测试: 解密失败处理"""
        with pytest.raises(ValueError):
            self.enc.decrypt("invalid_encrypted_data")

    def test_encrypt_dict_with_list(self):
        """测试: 包含列表的字典加密"""
        data = {
            "items": ["item1", "item2", "item3"],
            "config": {"host": "localhost", "port": 8080}
        }
        encrypted = self.enc.encrypt_dict(data)
        assert encrypted["items"][0] != "item1", "列表中的字符串应被加密"
        assert encrypted["config"]["host"] != "localhost", "嵌套字典中的字符串应被加密"
        assert encrypted["config"]["port"] == 8080, "数字应保持不变"

    def test_re_encrypt(self):
        """测试: 密钥轮换重新加密"""
        plaintext = "sensitive_data"
        encrypted = self.enc.encrypt(plaintext)

        new_key = "new_master_key_32_bytes_for_testing"
        re_encrypted = self.enc.re_encrypt(encrypted, new_key)

        # 恢复原密钥
        self.enc.master_key = "test_master_key_32_bytes_for_testing"
        self.enc._derive_key()

        # 原密钥无法解密新加密的数据（因为用的是新密钥）
        with pytest.raises(ValueError):
            self.enc.decrypt(re_encrypted)

        # 使用新密钥解密
        self.enc.master_key = new_key
        self.enc._derive_key()
        decrypted = self.enc.decrypt(re_encrypted)
        assert decrypted == plaintext, "使用新密钥应能解密"

    def test_generate_key(self):
        """测试: 生成随机密钥"""
        key1 = EncryptionManager.generate_key()
        key2 = EncryptionManager.generate_key()
        assert key1 != key2, "两次生成的密钥应不同"
        assert len(key1) >= 32, "密钥长度应>=32"
        assert isinstance(key1, str), "密钥应为字符串"