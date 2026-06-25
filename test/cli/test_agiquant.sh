#!/bin/bash
# File: test/cli/test_agiquant.sh
# 后端服务脚本测试

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
AGIQUANT_SH="$PROJECT_ROOT/sh/agiquant.sh"

# 颜色定义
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

# 测试 agiquant.sh 命令
test_agiquant_commands() {
    print_section "测试 agiquant.sh 命令"

    # 1. 测试 info 命令
    echo "测试 info 命令..."
    $AGIQUANT_SH info
    print_result $? "info 命令执行成功"

    # 2. 测试 status 命令
    echo "测试 status 命令..."
    $AGIQUANT_SH status
    print_result $? "status 命令执行成功"

    # 3. 测试 logs 命令
    echo "测试 logs 命令..."
    $AGIQUANT_SH logs -n 5
    print_result $? "logs 命令执行成功"

    # 4. 测试 help 显示
    echo "测试帮助信息..."
    $AGIQUANT_SH 2>&1 | grep -q "用法"
    print_result $? "帮助信息显示正确"

    # 5. 测试无效命令
    echo "测试无效命令..."
    $AGIQUANT_SH invalid_command 2>/dev/null && {
        echo -e "${RED}✗${NC} 无效命令应该报错"
        exit 1
    } || {
        echo -e "${GREEN}✓${NC} 无效命令正确报错"
    }
}

# 运行测试
test_agiquant_commands

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  所有 agiquant.sh 测试通过${NC}"
echo -e "${GREEN}========================================${NC}"