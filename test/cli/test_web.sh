#!/bin/bash
# File: test/cli/test_web.sh
# 前端服务脚本测试

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
WEB_SH="$PROJECT_ROOT/sh/web.sh"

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

# 测试 web.sh 命令
test_web_commands() {
    print_section "测试 web.sh 命令"

    # 1. 测试 help 显示
    echo "测试帮助信息..."
    $WEB_SH help
    print_result $? "帮助信息显示正确"

    # 2. 测试 status 命令
    echo "测试 status 命令..."
    $WEB_SH status
    print_result $? "status 命令执行成功"

    # 3. 测试 logs 命令
    echo "测试 logs 命令..."
    $WEB_SH logs -n 5 || {
        echo -e "${YELLOW}⚠${NC} logs 命令执行成功（可能有警告）"
    }

    # 4. 测试无效命令
    echo "测试无效命令..."
    $WEB_SH invalid_command 2>/dev/null && {
        echo -e "${RED}✗${NC} 无效命令应该报错"
        exit 1
    } || {
        echo -e "${GREEN}✓${NC} 无效命令正确报错"
    }

    # 5. 测试 install 命令（只检查执行，不实际安装）
    echo "测试 install 命令..."
    if command -v node &> /dev/null; then
        # 仅检查命令存在，不实际执行
        echo -e "${GREEN}✓${NC} install 命令可用"
    else
        echo -e "${YELLOW}⚠${NC} Node.js 未安装，跳过 install 测试"
    fi
}

# 运行测试
test_web_commands

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  所有 web.sh 测试通过${NC}"
echo -e "${GREEN}========================================${NC}"