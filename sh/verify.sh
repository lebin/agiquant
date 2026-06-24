#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/verify.sh

# AgiQuant 功能验证脚本
# 用于测试前后端所有核心功能是否正常

set -e

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

BASE_URL="http://localhost:8000"
FRONTEND_URL="http://localhost:3000"
TOKEN=""
PASS_COUNT=0
FAIL_COUNT=0

# ==================== 打印函数 ====================
print_result() {
    local test_name=$1
    local status=$2
    local detail=$3

    if [ "$status" = "PASS" ]; then
        echo -e "${GREEN}✓${NC} $test_name"
        [ -n "$detail" ] && echo -e "   ${GREEN}$detail${NC}"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${RED}✗${NC} $test_name"
        [ -n "$detail" ] && echo -e "   ${RED}$detail${NC}"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
}

print_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# ==================== 测试函数 ====================

test_backend_service() {
    echo "检查后端服务..."
    if curl -s "$BASE_URL/health" > /dev/null 2>&1; then
        local version=$(curl -s $BASE_URL/health | python3 -c 'import sys,json; print(json.load(sys.stdin)["version"])' 2>/dev/null || echo "未知")
        print_result "后端服务" "PASS" "版本: $version"
        return 0
    else
        print_result "后端服务" "FAIL" "无法访问 $BASE_URL/health"
        return 1
    fi
}

test_frontend_service() {
    echo "检查前端服务..."
    if curl -s -o /dev/null -w "%{http_code}" "$FRONTEND_URL" 2>/dev/null | grep -q "200\|304"; then
        print_result "前端服务" "PASS" "可访问 $FRONTEND_URL"
        return 0
    else
        print_result "前端服务" "FAIL" "无法访问 $FRONTEND_URL"
        return 1
    fi
}

test_user_login() {
    echo "测试登录接口..."
    local response=$(curl -s -X POST "$BASE_URL/api/auth/login" \
        -H "Content-Type: application/json" \
        -d '{"username":"admin","password":"123456"}')

    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert data.get('token')" > /dev/null 2>&1; then
        TOKEN=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
        local username=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin)['user_info']['username'])")
        print_result "用户登录" "PASS" "用户名: $username"
        return 0
    else
        print_result "用户登录" "FAIL" "登录失败"
        return 1
    fi
}

test_user_info() {
    echo "测试获取用户信息..."
    local response=$(curl -s "$BASE_URL/api/auth/info?token=$TOKEN")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert data.get('username')" > /dev/null 2>&1; then
        print_result "用户信息" "PASS" "Token有效"
        return 0
    else
        print_result "用户信息" "FAIL" "获取用户信息失败"
        return 1
    fi
}

test_symbol_list() {
    echo "测试品种列表..."
    local response=$(curl -s "$BASE_URL/api/v1/symbol/list?page=1&page_size=10")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'items' in data" > /dev/null 2>&1; then
        local total=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin).get('total', 0))")
        print_result "品种列表" "PASS" "总数: $total"
        return 0
    else
        print_result "品种列表" "FAIL" "获取品种列表失败"
        return 1
    fi
}

test_strategy_list() {
    echo "测试策略列表..."
    local response=$(curl -s "$BASE_URL/api/v1/strategy/list?page=1&page_size=10")
    if echo "$response" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
        local total=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin).get('total', 0))")
        print_result "策略列表" "PASS" "策略总数: $total"
        return 0
    else
        print_result "策略列表" "FAIL" "获取策略列表失败"
        return 1
    fi
}

test_strategy_plugins() {
    echo "测试策略插件..."
    local response=$(curl -s "$BASE_URL/api/v1/strategy/plugins")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert isinstance(data, list)" > /dev/null 2>&1; then
        local count=$(echo "$response" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))")
        print_result "策略插件" "PASS" "可用插件数: $count"
        return 0
    else
        print_result "策略插件" "FAIL" "获取策略插件失败"
        return 1
    fi
}

test_backtest_tasks() {
    echo "测试回测任务列表..."
    local response=$(curl -s "$BASE_URL/api/v1/backtest/tasks?page=1&page_size=10")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'items' in data" > /dev/null 2>&1; then
        print_result "回测任务列表" "PASS" "回测API正常"
        return 0
    else
        print_result "回测任务列表" "FAIL" "获取回测列表失败"
        return 1
    fi
}

test_data_sources() {
    echo "测试数据源列表..."
    local response=$(curl -s "$BASE_URL/api/v1/config/data_sources")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'items' in data" > /dev/null 2>&1; then
        local count=$(echo "$response" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['items']))")
        print_result "数据源列表" "PASS" "数据源数量: $count"
        return 0
    else
        print_result "数据源列表" "FAIL" "获取数据源列表失败"
        return 1
    fi
}

test_trading_interfaces() {
    echo "测试交易接口列表..."
    local response=$(curl -s "$BASE_URL/api/v1/config/trading_interfaces")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'items' in data" > /dev/null 2>&1; then
        local count=$(echo "$response" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['items']))")
        print_result "交易接口列表" "PASS" "接口数量: $count"
        return 0
    else
        print_result "交易接口列表" "FAIL" "获取交易接口列表失败"
        return 1
    fi
}

test_portfolio_summary() {
    echo "测试投资组合摘要..."
    local response=$(curl -s "$BASE_URL/api/v1/portfolio/summary")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin)" > /dev/null 2>&1; then
        print_result "投资组合摘要" "PASS" "投资组合API正常"
        return 0
    else
        print_result "投资组合摘要" "FAIL" "获取投资组合摘要失败"
        return 1
    fi
}

test_factors() {
    echo "测试因子列表..."
    local response=$(curl -s "$BASE_URL/api/v1/factor/list")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'items' in data" > /dev/null 2>&1; then
        local count=$(echo "$response" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['items']))")
        print_result "因子列表" "PASS" "因子数量: $count"
        return 0
    else
        print_result "因子列表" "FAIL" "获取因子列表失败（可能功能未启用）"
        return 1
    fi
}

test_notification_unread() {
    echo "测试未读消息..."
    local response=$(curl -s "$BASE_URL/api/v1/notification/unread-count")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'count' in data" > /dev/null 2>&1; then
        local count=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin)['count'])")
        print_result "未读消息" "PASS" "未读: $count"
        return 0
    else
        print_result "未读消息" "FAIL" "获取未读消息失败（可能功能未启用）"
        return 1
    fi
}

test_health_check() {
    echo "测试健康检查..."
    local response=$(curl -s "$BASE_URL/api/v1/health/")
    if echo "$response" | python3 -c "import sys,json; data=json.load(sys.stdin); assert data.get('status')" > /dev/null 2>&1; then
        local status=$(echo "$response" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
        print_result "健康检查" "PASS" "状态: $status"
        return 0
    else
        print_result "健康检查" "FAIL" "健康检查失败"
        return 1
    fi
}

# ==================== 主函数 ====================

main() {
    print_section "AgiQuant 功能验证"

    # 服务状态
    test_backend_service || exit 1
    test_frontend_service

    # 用户认证
    test_user_login || exit 1
    test_user_info

    # 行情与策略
    test_symbol_list
    test_strategy_list
    test_strategy_plugins

    # 回测与配置
    test_backtest_tasks
    test_data_sources
    test_trading_interfaces

    # 投资组合
    test_portfolio_summary

    # 高级功能（可选）
    test_factors
    test_notification_unread
    test_health_check

    # ==================== 总结 ====================
    print_section "验证结果汇总"
    echo ""
    echo -e "${GREEN}通过: $PASS_COUNT${NC}"
    echo -e "${RED}失败: $FAIL_COUNT${NC}"
    echo ""
    echo -e "${BLUE}访问地址:${NC}"
    echo -e "  ${BLUE}前端:${NC} http://localhost:3000"
    echo -e "  ${BLUE}后端API:${NC} http://localhost:8000"
    echo -e "  ${BLUE}API文档:${NC} http://localhost:8000/docs"
    echo ""
    echo -e "${BLUE}默认账号:${NC} admin / 123456"

    if [ $FAIL_COUNT -eq 0 ]; then
        echo ""
        echo -e "${GREEN}✅ 所有测试通过！${NC}"
        exit 0
    else
        echo ""
        echo -e "${YELLOW}⚠️ 部分测试失败，请检查相关功能${NC}"
        exit 1
    fi
}

main "$@"