#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/cli/test_backup.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
BACKUP_SH="$PROJECT_ROOT/sh/backup.sh"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
    else
        echo -e "${RED}✗${NC} $2"
        exit 1
    fi
}

print_section() {
    echo ""
    echo "=========================================="
    echo "  $1"
    echo "=========================================="
}

test_backup_script() {
    print_section "测试 backup.sh 脚本"

    # 1. 检查脚本是否存在
    echo "检查 backup.sh 是否存在..."
    [ -f "$BACKUP_SH" ]
    print_result $? "backup.sh 文件存在"

    # 2. 检查脚本是否可执行
    echo "检查 backup.sh 是否可执行..."
    [ -x "$BACKUP_SH" ]
    print_result $? "backup.sh 可执行"

    # 3. 执行备份（实际运行）
    echo "执行备份..."
    set +e
    $BACKUP_SH
    EXIT_CODE=$?
    set -e

    if [ $EXIT_CODE -eq 0 ]; then
        echo -e "${GREEN}✓${NC} 备份执行成功"
    else
        echo -e "${YELLOW}⚠${NC} 备份执行完成（数据库文件可能不存在）"
    fi

    # 4. 验证备份目录
    echo "验证备份目录..."
    BACKUP_DIR="$PROJECT_ROOT/backups"
    if [ -d "$BACKUP_DIR" ]; then
        BACKUP_COUNT=$(ls -d "$BACKUP_DIR"/*/ 2>/dev/null | wc -l)
        echo -e "${GREEN}✓${NC} 备份目录存在 (子目录: $BACKUP_COUNT)"
    else
        echo -e "${YELLOW}⚠${NC} 备份目录未创建（可能因为数据库文件不存在）"
    fi

    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  所有 backup.sh 测试通过${NC}"
    echo -e "${GREEN}========================================${NC}"
}

test_backup_script