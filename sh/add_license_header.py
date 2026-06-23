#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/add_license_header.py

"""
批量添加 SPDX 许可说明到所有 Python 文件头部
用法: python sh/add_license_header.py [--dry-run]
"""

import os
import sys
import argparse
from pathlib import Path

LICENSE_HEADER = """#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: """


def should_process_file(filepath: Path) -> bool:
    if filepath.suffix != '.py':
        return False
    if 'venv' in filepath.parts or '.venv' in filepath.parts:
        return False
    return True


def add_license_header(filepath: Path, dry_run: bool = False) -> bool:
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        if 'SPDX-FileCopyrightText' in content and 'SPDX-License-Identifier' in content:
            return False

        lines = content.split('\n')
        if content.startswith('#!/usr/bin/env'):
            content = '\n'.join(content.split('\n')[1:])

        while lines and (lines[0].strip().startswith('#') or lines[0].strip() == ''):
            if 'SPDX-FileCopyrightText' in lines[0] or 'SPDX-License-Identifier' in lines[0]:
                lines.pop(0)
                continue
            if lines[0].strip().startswith('#') and not lines[0].strip().startswith('#!'):
                if len(lines) > 1 and not lines[1].strip().startswith(('def', 'class', 'import', 'from', '"""', "'''")):
                    lines.pop(0)
                else:
                    break
            else:
                break
        content = '\n'.join(lines)

        rel_path = str(filepath.relative_to(Path.cwd()))
        new_content = LICENSE_HEADER + rel_path + '\n\n' + content

        if dry_run:
            print(f"[DRY RUN] 将修改: {filepath}")
            return True

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)

        print(f"✅ 已添加许可说明: {filepath}")
        return True

    except Exception as e:
        print(f"❌ 处理失败 {filepath}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='批量添加 SPDX 许可说明')
    parser.add_argument('--dry-run', action='store_true', help='仅模拟运行')
    parser.add_argument('--path', type=str, default='.', help='指定要处理的目录')
    args = parser.parse_args()

    root_path = Path(args.path).resolve()
    print(f"扫描目录: {root_path}")

    modified_count = 0
    total_count = 0

    for pyfile in root_path.rglob('*.py'):
        if should_process_file(pyfile):
            total_count += 1
            if add_license_header(pyfile, args.dry_run):
                modified_count += 1

    print(f"\n处理完成: 共扫描 {total_count} 个文件，{'将修改' if args.dry_run else '已修改'} {modified_count} 个文件")


if __name__ == '__main__':
    main()