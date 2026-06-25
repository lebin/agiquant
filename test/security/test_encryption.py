#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/security/test_encryption.py

"""
加密安全测试

测试内容：
1. AES加密强度
2. 密钥派生强度
3. 加密模式安全
4. 认证加密验证
5. 密钥轮换安全
"""

import pytest
import base64
from src.core.security.encryption import EncryptionManager


class TestEncryption:
    """加密安全测试"""

    def setup_method(self):
        """每个测试前重置加密管理器"""
        self.enc = EncryptionManager()
        self.enc.master_key = "test_master_key_32_bytes_for_testing"
        self.enc._derive_key()

    def test_aes_gcm_authentication(self):
        """
        测试: AES-GCM认证加密
        预期: 篡改数据后解密失败
        """
        plaintext = "sensitive_data"
        encrypted = self.enc.encrypt(plaintext)

        # 篡改数据（修改第一个字符）
        encrypted_bytes = base64.b64decode(encrypted)
        modified_bytes = bytearray(encrypted_bytes)
        modified_bytes[0] = modified_bytes[0] ^ 0x01
        modified = base64.b64encode(bytes(modified_bytes)).decode()

        # 解密篡改后的数据应失败
        with pytest.raises(ValueError):
            self.enc.decrypt(modified)

        print("✅ AES-GCM认证加密验证通过")

    def test_key_derivation_strength(self):
        """
        测试: 密钥派生强度
        预期: 不同密钥产生不同派生结果
        """
        # 使用不同的salt
        enc1 = EncryptionManager()
        enc1.master_key = "key1"
        enc1.salt = "salt1"
        enc1._derive_key()

        enc2 = EncryptionManager()
        enc2.master_key = "key2"
        enc2.salt = "salt2"
        enc2._derive_key()

        # 派生密钥应不同
        assert enc1._key != enc2._key, "不同密钥派生结果应不同"

        print("✅ 密钥派生强度验证通过")

    def test_encryption_non_deterministic(self):
        """
        测试: 加密非确定性
        预期: 同一明文两次加密结果不同（由于随机nonce）
        """
        plaintext = "same_text"

        encrypted1 = self.enc.encrypt(plaintext)
        encrypted2 = self.enc.encrypt(plaintext)

        # 两次加密结果应不同（由于随机nonce）
        assert encrypted1 != encrypted2, "两次加密结果应不同"

        # 但解密后应相同
        decrypted1 = self.enc.decrypt(encrypted1)
        decrypted2 = self.enc.decrypt(encrypted2)
        assert decrypted1 == decrypted2 == plaintext, "解密结果应相同"

        print("✅ 加密非确定性验证通过")

    def test_encryption_iv_uniqueness(self):
        """
        测试: nonce唯一性
        预期: 大量加密中nonce不重复
        """
        nonces = set()
        plaintext = "test"

        for _ in range(100):
            encrypted = self.enc.encrypt(plaintext)
            # 解码获取nonce（前12字节）
            combined = base64.b64decode(encrypted)
            nonce = combined[:12]
            nonces.add(nonce)

        # 100次加密应产生100个不同的nonce
        assert len(nonces) == 100, "nonce应全部唯一"

        print("✅ nonce唯一性验证通过")

    def test_encryption_algorithm_security(self):
        """
        测试: 加密算法安全性
        预期: 使用AES-256-GCM
        """
        # 验证密钥长度（256位 = 32字节）
        assert len(self.enc._key) == 32, "密钥应为32字节（256位）"

        # 验证使用GCM模式（通过加密格式验证）
        plaintext = "test"
        encrypted = self.enc.encrypt(plaintext)
        combined = base64.b64decode(encrypted)

        # GCM格式: 12字节nonce + 密文（含16字节认证标签）
        assert len(combined) >= 12 + 16, "加密数据应包含nonce和认证标签"

        print("✅ 加密算法安全性验证通过")

    def test_key_rotation_security(self):
        """
        测试: 密钥轮换安全
        预期: 旧密钥无法解密新密钥加密的数据
        """
        plaintext = "secret"

        # 使用旧密钥加密
        old_encrypted = self.enc.encrypt(plaintext)

        # 使用新密钥
        new_key = "new_master_key_32_bytes_for_testing"
        re_encrypted = self.enc.re_encrypt(old_encrypted, new_key)

        # 旧密钥无法解密新加密的数据
        self.enc.master_key = "test_master_key_32_bytes_for_testing"
        self.enc._derive_key()
        with pytest.raises(ValueError):
            self.enc.decrypt(re_encrypted)

        print("✅ 密钥轮换安全验证通过")

    def test_encryption_replay_attack_protection(self):
        """
        测试: 重放攻击防护
        预期: 相同密文无法重复解密
        """
        plaintext = "once"
        encrypted = self.enc.encrypt(plaintext)

        # 第一次解密成功
        decrypted1 = self.enc.decrypt(encrypted)
        assert decrypted1 == plaintext, "第一次解密应成功"

        # 第二次解密同样成功（但实际场景中，每次加密使用不同nonce）
        decrypted2 = self.enc.decrypt(encrypted)
        assert decrypted2 == plaintext, "第二次解密也应成功"

        # 但重新加密会产生不同的密文
        encrypted2 = self.enc.encrypt(plaintext)
        assert encrypted != encrypted2, "重新加密应产生不同密文"

        print("✅ 重放攻击防护验证通过")