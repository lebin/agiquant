#!/bin/bash
# File: test/cli/test_manage.sh
# 统一管理脚本测试

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
MANAGE_SH="$PROJECT_ROOT/sh/manage.sh"

RED='\033[0;31m'
GREEN='\033[0;32m'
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

# 测试 manage.sh 命令
test_manage_commands() {
    print_section "测试 manage.sh 命令"

    # 1. 测试 help 显示
    echo "测试帮助信息..."
    $MANAGE_SH help
    print_result $? "帮助信息显示正确"

    # 2. 测试 status 命令（所有服务）
    echo "测试 status all 命令..."
    $MANAGE_SH status all
    print_result $? "status all 命令执行成功"

    # 3. 测试 status 命令（单个服务）
    echo "测试 status backend 命令..."
    $MANAGE_SH status backend
    print_result $? "status backend 命令执行成功"

    echo "测试 status frontend 命令..."
    $MANAGE_SH status frontend
    print_result $? "status frontend 命令执行成功"

    # 4. 测试无效命令
    echo "测试无效命令..."
    $MANAGE_SH invalid_command 2>/dev/null && {
        echo -e "${RED}✗${NC} 无效命令应该报错"
        exit 1
    } || {
        echo -e "${GREEN}✓${NC} 无效命令正确报错"
    }

    # 5. 测试无效服务
    echo "测试无效服务..."
    $MANAGE_SH start invalid_service 2>/dev/null && {
        echo -e "${RED}✗${NC} 无效服务应该报错"
        exit 1
    } || {
        echo -e "${GREEN}✓${NC} 无效服务正确报错"
    }
}

# 运行测试
test_manage_commands

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  所有 manage.sh 测试通过${NC}"
echo -e "${GREEN}========================================${NC}"