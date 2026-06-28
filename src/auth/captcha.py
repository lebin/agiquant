#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: captcha.py
# 相对路径: src/auth/captcha.py
# 功能: 验证码生成和验证模块
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
验证码模块

功能：
1. 生成图形验证码（SVG格式）
2. 验证用户输入的验证码
3. 验证码缓存（内存存储，自动过期）

设计原则：
- 无需外部依赖（如PIL）
- 使用SVG生成，清晰美观
- 支持干扰线和噪点
- 5分钟自动过期
"""

import random
import string
import time
import hashlib
import base64
from typing import Tuple, Optional
from io import StringIO


class CaptchaGenerator:
    """验证码生成器"""

    def __init__(self):
        self._cache = {}  # uuid -> (code, expire_time)
        self._cache_timeout = 300  # 5分钟过期

    def generate(self, width: int = 200, height: int = 60, length: int = 4) -> Tuple[str, str]:
        """
        生成验证码

        Args:
            width: 图片宽度
            height: 图片高度
            length: 验证码长度

        Returns:
            (uuid, svg_data): UUID用于后续验证，SVG是验证码图片
        """
        # 生成随机验证码
        code = ''.join(random.choices(string.digits, k=length))

        # 生成唯一ID
        uuid_str = hashlib.md5(f"{code}{time.time()}".encode()).hexdigest()[:16]

        # 缓存验证码
        self._cache[uuid_str] = (code, time.time() + self._cache_timeout)

        # 清理过期缓存
        self._cleanup()

        # 生成SVG
        svg = self._generate_svg(code, width, height)

        return uuid_str, svg

    def verify(self, uuid: str, code: str) -> bool:
        """
        验证验证码

        Args:
            uuid: 验证码UUID
            code: 用户输入的验证码

        Returns:
            验证是否成功
        """
        if not uuid or not code:
            return False

        # 获取缓存的验证码
        cached = self._cache.get(uuid)
        if not cached:
            return False

        stored_code, expire_time = cached

        # 检查是否过期
        if time.time() > expire_time:
            del self._cache[uuid]
            return False

        # 验证（忽略大小写）
        success = code.upper() == stored_code.upper()

        # 验证成功后删除
        if success:
            del self._cache[uuid]

        return success

    def _cleanup(self):
        """清理过期缓存"""
        now = time.time()
        expired = [k for k, v in self._cache.items() if v[1] < now]
        for k in expired:
            del self._cache[k]

    def _generate_svg(self, code: str, width: int, height: int) -> str:
        """
        生成SVG验证码图片

        Args:
            code: 验证码文本
            width: 图片宽度
            height: 图片高度

        Returns:
            SVG字符串
        """
        # 随机颜色
        def random_color():
            return f"#{random.randint(100, 200):02x}{random.randint(100, 200):02x}{random.randint(100, 200):02x}"

        # 背景色
        bg_color = "#f0f0f0"

        # 生成干扰线
        lines = ""
        for _ in range(6):
            x1 = random.randint(0, width)
            y1 = random.randint(0, height)
            x2 = random.randint(0, width)
            y2 = random.randint(0, height)
            color = random_color()
            lines += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"/>'

        # 生成噪点
        dots = ""
        for _ in range(80):
            x = random.randint(0, width)
            y = random.randint(0, height)
            color = random_color()
            dots += f'<circle cx="{x}" cy="{y}" r="1.5" fill="{color}"/>'

        # 生成文字
        texts = ""
        char_width = width // (len(code) + 1)
        for i, char in enumerate(code):
            x = char_width * (i + 1)
            y = random.randint(38, 50)
            color = random_color()
            rotation = random.randint(-15, 15)
            font_size = random.randint(30, 40)
            texts += f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{font_size}" fill="{color}" transform="rotate({rotation}, {x}, {y})">{char}</text>'

        # 组合SVG
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
  <rect width="100%" height="100%" fill="{bg_color}"/>
  {lines}
  {dots}
  {texts}
</svg>'''

        return svg


# 全局单例
captcha_generator = CaptchaGenerator()
