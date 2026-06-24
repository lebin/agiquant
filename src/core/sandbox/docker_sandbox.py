#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/sandbox/docker_sandbox.py

"""
Docker容器沙箱 - 隔离执行自定义策略

功能：
1. 在Docker容器中执行策略代码
2. 资源配额限制（CPU/内存）
3. 网络隔离
4. 执行超时控制

设计原则：
- 完全隔离，不影响主进程
- 资源可控，防止恶意代码
- 自动清理，无残留
"""

import io
import json
import uuid
import os
import tempfile
from typing import Dict, Optional
import docker
from src.core.utils.logger import logger


class DockerSandbox:
    """Docker容器沙箱"""

    def __init__(self):
        """初始化Docker沙箱"""
        try:
            self.client = docker.from_env()
            self.image_name = "agiquant-strategy-sandbox:latest"
            self._ensure_image()
        except Exception as e:
            logger.warning(f"Docker不可用: {e}")
            self.client = None

    def _ensure_image(self):
        """确保沙箱镜像存在"""
        if not self.client:
            return

        try:
            self.client.images.get(self.image_name)
        except docker.errors.ImageNotFound:
            # 构建沙箱镜像
            dockerfile = """
FROM python:3.12-slim
RUN pip install numpy pandas
RUN useradd -m -s /bin/bash strategy
USER strategy
WORKDIR /home/strategy
"""
            try:
                image, _ = self.client.images.build(
                    fileobj=io.BytesIO(dockerfile.encode('utf-8')),
                    tag=self.image_name,
                    rm=True
                )
                logger.info(f"沙箱镜像构建完成: {self.image_name}")
            except Exception as e:
                logger.error(f"构建沙箱镜像失败: {e}")
                raise

    def execute(self, code: str, symbol: str, bar_data: dict,
                timeout: int = 10) -> Dict:
        """
        在容器中执行策略代码

        Args:
            code: 策略源码
            symbol: 品种代码
            bar_data: K线数据
            timeout: 执行超时（秒）

        Returns:
            策略信号结果
        """
        if not self.client:
            return {'action': 'hold', 'error': 'Docker不可用'}

        exec_id = str(uuid.uuid4())[:8]

        script = f"""
import json
import sys

{code}

try:
    strategy = CustomStrategy()
    bar = Bar(symbol="{symbol}", **{json.dumps(bar_data)})
    result = strategy.on_bar(bar)
    print(json.dumps(result.__dict__ if result else {{"action": "hold"}}))
except Exception as e:
    print(json.dumps({{"action": "hold", "error": str(e)}}))
"""

        with tempfile.TemporaryDirectory() as tmpdir:
            script_path = os.path.join(tmpdir, f"strategy_{exec_id}.py")
            with open(script_path, 'w') as f:
                f.write(script)

            try:
                output = self.client.containers.run(
                    image=self.image_name,
                    command=f"python /home/strategy/strategy_{exec_id}.py",
                    volumes={tmpdir: {"bind": "/home/strategy", "mode": "rw"}},
                    mem_limit="256m",
                    cpu_period=100000,
                    cpu_quota=50000,
                    network_disabled=True,
                    timeout=timeout,
                    remove=True
                )

                result = json.loads(output.decode())
                return result

            except docker.errors.ContainerError as e:
                logger.error(f"容器执行错误: {e.stderr}")
                return {"action": "hold", "error": str(e.stderr)}
            except docker.errors.TimeoutError:
                logger.error(f"策略执行超时: {timeout}秒")
                return {"action": "hold", "error": "执行超时"}
            except Exception as e:
                logger.error(f"沙箱执行失败: {e}")
                return {"action": "hold", "error": str(e)}