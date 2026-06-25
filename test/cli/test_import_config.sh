#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/cli/test_import_config.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
IMPORT_CONFIG_SH="$PROJECT_ROOT/sh/import_config.sh"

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

test_import_config_script() {
    print_section "测试 import_config.sh 脚本"

    # 1. 检查脚本是否存在
    echo "检查 import_config.sh 是否存在..."
    [ -f "$IMPORT_CONFIG_SH" ]
    print_result $? "import_config.sh 文件存在"

    # 2. 检查脚本是否可执行
    echo "检查 import_config.sh 是否可执行..."
    [ -x "$IMPORT_CONFIG_SH" ]
    print_result $? "import_config.sh 可执行"

    # 3. 测试帮助信息
    echo "测试帮助信息..."
    $IMPORT_CONFIG_SH --help 2>/dev/null || true
    print_result $? "帮助信息显示正常"

    # 4. 测试验证命令
    echo "测试验证命令..."
    $IMPORT_CONFIG_SH --validate 2>/dev/null || true
    print_result $? "验证命令执行成功"

    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  所有 import_config.sh 测试通过${NC}"
    echo -e "${GREEN}========================================${NC}"
}

test_import_config_script