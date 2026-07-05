#!/usr/bin/env python3
"""
CLI测试配置

设置测试环境变量，确保CLI命令可以正常运行
"""

import os
import sys

# 设置测试环境变量
os.environ.setdefault("AITRADING_MASTER_KEY", "test-mode-key")
os.environ.setdefault("ENABLE_HEALTH_CHECK", "0")
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production")

# 确保项目根目录在sys.path中
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
