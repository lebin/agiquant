#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/import_config.py

"""
配置导入脚本 - 从 CSV 文件导入期货配置
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.futures_config_manager import FuturesConfigManager


def import_futures_config(csv_file: str, merge: bool = False):
    """从 CSV 导入期货配置"""
    if not Path(csv_file).exists():
        print(f"错误: 文件不存在 {csv_file}")
        return False

    configs = {}
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            base_code = row['base_code']
            config = {
                'name': row['name'],
                'exchange': row['exchange'],
                'margin_rate': float(row['margin_rate']),
                'commission': {
                    'type': row['commission_type'],
                    'value': float(row['commission_value']),
                    'min': float(row['commission_min']) if row['commission_min'] else None,
                    'max': float(row['commission_max']) if row['commission_max'] else None
                },
                'contract_multiplier': int(row['contract_multiplier']),
                'price_tick': float(row['price_tick'])
            }
            configs[base_code] = config

    manager = FuturesConfigManager()
    if merge:
        for k, v in configs.items():
            if k not in manager.default_config:
                manager.default_config[k] = v
    else:
        manager.default_config = configs
    manager.save_default_config()

    print(f"✅ 导入成功: {len(configs)} 个品种")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python import_config.py <csv_file> [--merge]")
        sys.exit(1)

    csv_file = sys.argv[1]
    merge = '--merge' in sys.argv
    import_futures_config(csv_file, merge)