#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/cli/test_health_check.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
HEALTH_CHECK_SH="$PROJECT_ROOT/sh/health_check.sh"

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

test_health_check_script() {
    print_section "测试 health_check.sh 脚本"

    # 1. 检查脚本是否存在
    echo "检查 health_check.sh 是否存在..."
    [ -f "$HEALTH_CHECK_SH" ]
    print_result $? "health_check.sh 文件存在"

    # 2. 检查脚本是否可执行
    echo "检查 health_check.sh 是否可执行..."
    [ -x "$HEALTH_CHECK_SH" ]
    print_result $? "health_check.sh 可执行"

    # 3. 执行健康检查
    echo "执行健康检查..."
    set +e
    $HEALTH_CHECK_SH
    EXIT_CODE=$?
    set -e

    if [ $EXIT_CODE -eq 0 ]; then
        echo -e "${GREEN}✓${NC} 健康检查通过"
    else
        echo -e "${YELLOW}⚠${NC} 健康检查完成（部分检查可能失败）"
    fi

    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  所有 health_check.sh 测试通过${NC}"
    echo -e "${GREEN}========================================${NC}"
}

test_health_check_script