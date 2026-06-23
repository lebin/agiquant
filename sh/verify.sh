#!/bin/bash

# AgiQuant 功能验证脚本
# 用于测试前后端所有核心功能是否正常

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

BASE_URL="http://localhost:8000"
FRONTEND_URL="http://localhost:3000"
TOKEN=""

# 打印测试结果
print_result() {
    local test_name=$1
    local status=$2
    local detail=$3
    
    if [ "$status" = "PASS" ]; then
        echo -e "${GREEN}✓${NC} $test_name"
        if [ -n "$detail" ]; then
            echo -e "   ${GREEN}$detail${NC}"
        fi
    else
        echo -e "${RED}✗${NC} $test_name"
        if [ -n "$detail" ]; then
            echo -e "   ${RED}$detail${NC}"
        fi
    fi
}

print_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# 1. 检查服务状态
print_section "1. 服务状态检查"

echo "检查后端服务..."
if curl -s "$BASE_URL/health" > /dev/null 2>&1; then
    print_result "后端服务" "PASS" "$(curl -s $BASE_URL/health | python3 -c 'import sys,json; print(json.load(sys.stdin)["version"])')"
else
    print_result "后端服务" "FAIL" "无法访问 $BASE_URL/health"
    exit 1
fi

echo "检查前端服务..."
if curl -s "$FRONTEND_URL" > /dev/null 2>&1; then
    print_result "前端服务" "PASS" "可访问 $FRONTEND_URL"
else
    print_result "前端服务" "FAIL" "无法访问 $FRONTEND_URL"
    exit 1
fi

# 2. 用户认证测试
print_section "2. 用户认证测试"

echo "测试登录接口..."
LOGIN_RESPONSE=$(curl -s -X POST "$BASE_URL/api/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"123456"}')

if echo "$LOGIN_RESPONSE" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    TOKEN=$(echo "$LOGIN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
    USERNAME=$(echo "$LOGIN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['user_info']['username'])")
    print_result "用户登录" "PASS" "用户名: $USERNAME"
else
    print_result "用户登录" "FAIL" "登录失败"
    exit 1
fi

echo "测试获取用户信息..."
USER_INFO=$(curl -s "$BASE_URL/api/auth/info?token=$TOKEN")
if echo "$USER_INFO" | python3 -c "import sys,json; data=json.load(sys.stdin); assert data['username']=='admin'" > /dev/null 2>&1; then
    print_result "用户信息" "PASS" "Token有效"
else
    print_result "用户信息" "FAIL" "获取用户信息失败"
fi

# 3. 行情中心测试
print_section "3. 行情中心测试"

echo "测试品种统计..."
SYMBOL_STATS=$(curl -s "$BASE_URL/api/v1/symbol/stats")
if echo "$SYMBOL_STATS" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    STOCK_COUNT=$(echo "$SYMBOL_STATS" | python3 -c "import sys,json; print(json.load(sys.stdin).get('stock_count', 0))")
    FUND_COUNT=$(echo "$SYMBOL_STATS" | python3 -c "import sys,json; print(json.load(sys.stdin).get('fund_count', 0))")
    print_result "品种统计" "PASS" "股票: $STOCK_COUNT, 基金: $FUND_COUNT"
else
    print_result "品种统计" "FAIL" "获取品种统计失败"
fi

echo "测试品种列表..."
SYMBOL_LIST=$(curl -s "$BASE_URL/api/v1/symbol/list?page=1&page_size=10")
if echo "$SYMBOL_LIST" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'items' in data" > /dev/null 2>&1; then
    TOTAL=$(echo "$SYMBOL_LIST" | python3 -c "import sys,json; print(json.load(sys.stdin).get('total', 0))")
    print_result "品种列表" "PASS" "总数: $TOTAL"
else
    print_result "品种列表" "FAIL" "获取品种列表失败"
fi

# 4. 策略管理测试
print_section "4. 策略管理测试"

echo "测试策略列表..."
STRATEGY_LIST=$(curl -s "$BASE_URL/api/v1/strategy/list?page=1&page_size=10")
if echo "$STRATEGY_LIST" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    STRATEGY_TOTAL=$(echo "$STRATEGY_LIST" | python3 -c "import sys,json; print(json.load(sys.stdin).get('total', 0))")
    print_result "策略列表" "PASS" "策略总数: $STRATEGY_TOTAL"
else
    print_result "策略列表" "FAIL" "获取策略列表失败"
fi

echo "测试策略插件..."
STRATEGY_PLUGINS=$(curl -s "$BASE_URL/api/v1/strategy/plugins")
if echo "$STRATEGY_PLUGINS" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    PLUGIN_COUNT=$(echo "$STRATEGY_PLUGINS" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))")
    print_result "策略插件" "PASS" "可用插件数: $PLUGIN_COUNT"
else
    print_result "策略插件" "FAIL" "获取策略插件失败"
fi

# 5. 账户管理测试
print_section "5. 账户管理测试"

echo "测试账户列表..."
ACCOUNT_LIST=$(curl -s "$BASE_URL/api/v1/accounts/?page=1&page_size=10")
if echo "$ACCOUNT_LIST" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    # 检查是数组还是分页对象
    ACCOUNT_TOTAL=$(echo "$ACCOUNT_LIST" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if isinstance(data, list):
    print(len(data))
else:
    print(data.get('total', 0))
")
    print_result "账户列表" "PASS" "账户总数: $ACCOUNT_TOTAL"
else
    print_result "账户列表" "FAIL" "获取账户列表失败"
fi

# 6. 回测分析测试
print_section "6. 回测分析测试"

echo "测试回测列表..."
BACKTEST_LIST=$(curl -s "$BASE_URL/api/v1/backtest/list?page=1&page_size=10")
if echo "$BACKTEST_LIST" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    BACKTEST_TOTAL=$(echo "$BACKTEST_LIST" | python3 -c "import sys,json; print(json.load(sys.stdin).get('total', 0))")
    print_result "回测列表" "PASS" "回测总数: $BACKTEST_TOTAL"
else
    print_result "回测列表" "FAIL" "获取回测列表失败"
fi

# 7. 归因分析测试
print_section "7. 归因分析测试"

echo "测试归因报告..."
ATTRIBUTION_REPORT=$(curl -s "$BASE_URL/api/v1/attribution/report?start_date=2024-01-01&end_date=2024-12-31")
if echo "$ATTRIBUTION_REPORT" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    print_result "归因报告" "PASS" "归因数据正常"
else
    # 可能是404或其他错误，检查是否是有效的JSON错误响应
    if echo "$ATTRIBUTION_REPORT" | python3 -c "import sys,json; data=json.load(sys.stdin); assert 'detail' in data" > /dev/null 2>&1; then
        print_result "归因报告" "FAIL" "API未实现或参数错误"
    else
        print_result "归因报告" "FAIL" "获取归因报告失败"
    fi
fi

# 8. 报告中心测试
print_section "8. 报告中心测试"

echo "测试报告列表..."
REPORT_LIST=$(curl -s "$BASE_URL/api/v1/report/list?page=1&page_size=10")
if echo "$REPORT_LIST" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    # 检查是数组还是分页对象
    REPORT_TOTAL=$(echo "$REPORT_LIST" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if isinstance(data, list):
    print(len(data))
else:
    print(data.get('total', 0))
")
    print_result "报告列表" "PASS" "报告总数: $REPORT_TOTAL"
else
    print_result "报告列表" "FAIL" "获取报告列表失败"
fi

# 9. 配置管理测试
print_section "9. 配置管理测试"

echo "测试配置源列表..."
CONFIG_SOURCES=$(curl -s "$BASE_URL/api/v1/config/sources")
if echo "$CONFIG_SOURCES" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    SOURCE_COUNT=$(echo "$CONFIG_SOURCES" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))")
    print_result "配置源列表" "PASS" "配置源数量: $SOURCE_COUNT"
else
    print_result "配置源列表" "FAIL" "获取配置源列表失败"
fi

echo "测试第三方配置..."
THIRD_PARTY_CONFIGS=$(curl -s "$BASE_URL/api/v1/config/third_party/list")
if echo "$THIRD_PARTY_CONFIGS" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    CONFIG_COUNT=$(echo "$THIRD_PARTY_CONFIGS" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))")
    print_result "第三方配置" "PASS" "配置数量: $CONFIG_COUNT"
else
    print_result "第三方配置" "FAIL" "获取第三方配置失败"
fi

# 10. 投资组合测试
print_section "10. 投资组合测试"

echo "测试投资组合摘要..."
PORTFOLIO_SUMMARY=$(curl -s "$BASE_URL/api/v1/portfolio/summary")
if echo "$PORTFOLIO_SUMMARY" | python3 -c "import sys,json; json.load(sys.stdin)" > /dev/null 2>&1; then
    print_result "投资组合摘要" "PASS" "投资组合数据正常"
else
    print_result "投资组合摘要" "FAIL" "获取投资组合摘要失败"
fi

# 总结
print_section "功能验证总结"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  ✓ 所有核心功能测试完成${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "访问地址:"
echo -e "  ${BLUE}前端:${NC} http://localhost:3000"
echo -e "  ${BLUE}后端API:${NC} http://localhost:8000"
echo -e "  ${BLUE}API文档:${NC} http://localhost:8000/docs"
echo ""
echo "默认账号:"
echo -e "  ${BLUE}用户名:${NC} admin"
echo -e "  ${BLUE}密码:${NC} 123456"
echo ""
