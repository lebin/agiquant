#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
批量添加 SPDX 许可说明到所有 Python 文件头部
用法: python scripts/add_license_header.py [--dry-run]
"""

import os
import sys
import argparse
from pathlib import Path

LICENSE_HEADER = """#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""

def should_process_file(filepath: Path) -> bool:
    """判断是否需要处理该文件"""
    # 跳过非 Python 文件
    if filepath.suffix != '.py':
        return False
    # 跳过虚拟环境中的文件
    if 'venv' in filepath.parts or '.venv' in filepath.parts:
        return False
    # 跳过 __init__.py 文件（根据需求选择是否跳过）
    # if filepath.name == '__init__.py':
    #     return False
    return True

def add_license_header(filepath: Path, dry_run: bool = False) -> bool:
    """
    为单个文件添加 SPDX 许可说明
    返回 True 表示文件被修改，False 表示无需修改
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 检查是否已包含 SPDX 说明
        if 'SPDX-FileCopyrightText' in content and 'SPDX-License-Identifier' in content:
            # 如果已存在，检查是否内容一致
            lines = content.split('\n')
            # 如果前3行包含我们的说明，说明已经添加过了
            if len(lines) >= 3 and 'SPDX-FileCopyrightText: 2026' in lines[1]:
                return False
                
        # 移除原有的 #!/usr/bin/env 行（如果有）
        if content.startswith('#!/usr/bin/env'):
            content = '\n'.join(content.split('\n')[1:])
            
        # 移除原有的一行或多行注释（如果它们不是函数/类/import）
        lines = content.split('\n')
        while lines and (lines[0].strip().startswith('#') or lines[0].strip() == ''):
            # 如果这一行是 SPDX 说明，保留它？不，我们需要替换它
            if 'SPDX-FileCopyrightText' in lines[0] or 'SPDX-License-Identifier' in lines[0]:
                lines.pop(0)
                continue
            # 如果不是 SPDX 说明，检查是否应该移除（比如普通注释）
            # 为了安全，只移除开头连续的注释行，但保留文档字符串前的内容
            if lines[0].strip().startswith('#') and not lines[0].strip().startswith('#!'):
                # 如果后面有文档字符串，跳过？
                # 简单起见，我们只移除开头连续的注释行（最多10行）
                if len(lines) > 1 and not lines[1].strip().startswith(('def', 'class', 'import', 'from', '"""', "'''")):
                    lines.pop(0)
                else:
                    break
            else:
                break
        content = '\n'.join(lines)
        
        # 添加新的头部
        new_content = LICENSE_HEADER + content
        
        if dry_run:
            print(f"[DRY RUN] 将修改: {filepath}")
            return True
            
        # 写回文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
            
        print(f"✅ 已添加许可说明: {filepath}")
        return True
        
    except Exception as e:
        print(f"❌ 处理失败 {filepath}: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='批量添加 SPDX 许可说明到 Python 文件')
    parser.add_argument('--dry-run', action='store_true', help='仅模拟运行，不实际修改文件')
    parser.add_argument('--path', type=str, default='.', help='指定要处理的目录（默认为当前目录）')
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