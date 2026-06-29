#!/bin/bash
# ============================================================
# AgiQuant 全量自动测试脚本
#
# 自动执行：
#   1. 单元测试 (p0/p1/p2)
#   2. API集成测试
#   3. E2E Playwright 浏览器测试
#
# 用法:
#   bash sh/run_all_tests.sh                  # 运行所有测试
#   bash sh/run_all_tests.sh --quick           # 快速测试 (仅 p0)
#   bash sh/run_all_tests.sh --unit            # 仅单元测试
#   bash sh/run_all_tests.sh --api             # 仅API测试
#   bash sh/run_all_tests.sh --e2e             # 仅E2E测试
#   bash sh/run_all_tests.sh --e2e --headed    # E2E测试（可见浏览器）
# ============================================================

set -e

# 配置
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

PYTEST_OPTS="-v --tb=short --color=yes"
E2E_HEADED=false
RUN_UNIT=true
RUN_API=true
RUN_E2E=true
QUICK_MODE=false

# 解析参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --quick)
            QUICK_MODE=true
            shift
            ;;
        --unit)
            RUN_UNIT=true
            RUN_API=false
            RUN_E2E=false
            shift
            ;;
        --api)
            RUN_UNIT=false
            RUN_API=true
            RUN_E2E=false
            shift
            ;;
        --e2e)
            RUN_UNIT=false
            RUN_API=false
            RUN_E2E=true
            shift
            ;;
        --headed)
            E2E_HEADED=true
            shift
            ;;
        --all)
            RUN_UNIT=true
            RUN_API=true
            RUN_E2E=true
            shift
            ;;
        *)
            echo "未知参数: $1"
            echo "用法: bash sh/run_all_tests.sh [--quick|--unit|--api|--e2e|--headed|--all]"
            exit 1
            ;;
    esac
done

# 颜色输出
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

PASS_COUNT=0
FAIL_COUNT=0
SKIP_COUNT=0

print_header() {
    echo ""
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo ""
}

print_result() {
    local name="$1"
    local status="$2"
    local passed="$3"
    local failed="$4"
    local skipped="$5"
    
    if [ "$status" -eq 0 ]; then
        echo -e "${GREEN}✅ ${name}: 通过${NC} (passed=$passed, failed=$failed, skipped=$skipped)"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${RED}❌ ${name}: 失败${NC} (passed=$passed, failed=$failed, skipped=$skipped)"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
}

# 清理临时文件
cleanup() {
    echo ""
    echo -e "${YELLOW}清理测试临时文件...${NC}"
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
}

trap cleanup EXIT

# ============================================================
# 1. 环境检查
# ============================================================
print_header "AgiQuant 全量自动测试"

echo -e "${YELLOW}检查测试环境...${NC}"

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}错误: 未找到 python3${NC}"
    exit 1
fi
echo -e "  Python: $(python3 --version)"

# 检查pytest
if ! python3 -m pytest --version &> /dev/null 2>&1; then
    echo -e "${RED}错误: 未安装 pytest${NC}"
    exit 1
fi
echo -e "  pytest: $(python3 -m pytest --version 2>&1 | head -1)"

# 检查Playwright (E2E需要)
if [ "$RUN_E2E" = true ]; then
    if ! python3 -c "import playwright" &> /dev/null 2>&1; then
        echo -e "${YELLOW}警告: 未安装 playwright，跳过E2E测试${NC}"
        echo -e "${YELLOW}  安装: pip install playwright && playwright install chromium${NC}"
        RUN_E2E=false
    else
        echo -e "  playwright: 已安装"
    fi
fi

echo -e "${GREEN}环境检查完成${NC}"

# ============================================================
# 2. 单元测试
# ============================================================
if [ "$RUN_UNIT" = true ]; then
    print_header "阶段1: 单元测试 (test/unit/)"
    
    if [ "$QUICK_MODE" = true ]; then
        echo -e "${YELLOW}快速模式: 仅运行 p0 核心测试${NC}"
        python3 -m pytest test/unit/ $PYTEST_OPTS -m p0 --tb=short 2>&1 | tee /tmp/agiquant_unit_test.log
    else
        echo -e "${YELLOW}完整模式: 运行所有单元测试${NC}"
        python3 -m pytest test/unit/ $PYTEST_OPTS --tb=short 2>&1 | tee /tmp/agiquant_unit_test.log
    fi
    UNIT_EXIT=$?
    
    # 解析结果
    UNIT_PASSED=$(grep -oP '\d+(?= passed)' /tmp/agiquant_unit_test.log | tail -1 || echo "0")
    UNIT_FAILED=$(grep -oP '\d+(?= failed)' /tmp/agiquant_unit_test.log | tail -1 || echo "0")
    UNIT_SKIPPED=$(grep -oP '\d+(?= skipped)' /tmp/agiquant_unit_test.log | tail -1 || echo "0")
    
    print_result "单元测试" $UNIT_EXIT "${UNIT_PASSED:-0}" "${UNIT_FAILED:-0}" "${UNIT_SKIPPED:-0}"
fi

# ============================================================
# 3. API集成测试
# ============================================================
if [ "$RUN_API" = true ]; then
    print_header "阶段2: API集成测试 (test/api/)"
    
    if [ "$QUICK_MODE" = true ]; then
        echo -e "${YELLOW}快速模式: 仅运行 p0 核心API测试${NC}"
        python3 -m pytest test/api/ $PYTEST_OPTS -m p0 --tb=short 2>&1 | tee /tmp/agiquant_api_test.log
    else
        echo -e "${YELLOW}完整模式: 运行所有API测试${NC}"
        python3 -m pytest test/api/ $PYTEST_OPTS --tb=short 2>&1 | tee /tmp/agiquant_api_test.log
    fi
    API_EXIT=$?
    
    API_PASSED=$(grep -oP '\d+(?= passed)' /tmp/agiquant_api_test.log | tail -1 || echo "0")
    API_FAILED=$(grep -oP '\d+(?= failed)' /tmp/agiquant_api_test.log | tail -1 || echo "0")
    API_SKIPPED=$(grep -oP '\d+(?= skipped)' /tmp/agiquant_api_test.log | tail -1 || echo "0")
    
    print_result "API测试" $API_EXIT "${API_PASSED:-0}" "${API_FAILED:-0}" "${API_SKIPPED:-0}"
fi

# ============================================================
# 4. E2E Playwright 浏览器测试
# ============================================================
if [ "$RUN_E2E" = true ]; then
    print_header "阶段3: E2E Playwright 浏览器自动化测试"
    
    # 检查前后端服务是否运行
    echo -e "${YELLOW}检查服务状态...${NC}"
    
    BACKEND_OK=false
    FRONTEND_OK=false
    
    if curl -s --max-time 5 http://localhost:8000/docs &> /dev/null; then
        echo -e "  后端 (port 8000): ${GREEN}运行中${NC}"
        BACKEND_OK=true
    else
        echo -e "  后端 (port 8000): ${RED}未运行${NC}"
        echo -e "  ${YELLOW}请先启动后端: cd src && python main.py${NC}"
    fi
    
    if curl -s --max-time 5 http://localhost:5173 &> /dev/null; then
        echo -e "  前端 (port 5173): ${GREEN}运行中${NC}"
        FRONTEND_OK=true
    else
        echo -e "  前端 (port 5173): ${RED}未运行${NC}"
        echo -e "  ${YELLOW}请先启动前端: cd src/web && npm run dev${NC}"
    fi
    
    if [ "$BACKEND_OK" = true ] && [ "$FRONTEND_OK" = true ]; then
        E2E_FILES=$(ls test/playwright_*.py 2>/dev/null || echo "")
        if [ -z "$E2E_FILES" ]; then
            echo -e "${YELLOW}未找到E2E测试文件${NC}"
        else
            for e2e_file in test/playwright_*.py; do
                e2e_name=$(basename "$e2e_file" .py)
                echo ""
                echo -e "${YELLOW}运行: $e2e_name${NC}"
                
                if [ "$E2E_HEADED" = true ]; then
                    # 可见模式需要修改脚本中的 headless=True
                    python3 "$e2e_file" 2>&1 | tee "/tmp/agiquant_${e2e_name}.log"
                else
                    python3 "$e2e_file" 2>&1 | tee "/tmp/agiquant_${e2e_name}.log"
                fi
                E2E_EXIT=$?
                
                if [ $E2E_EXIT -eq 0 ]; then
                    echo -e "${GREEN}✅ ${e2e_name}: 通过${NC}"
                else
                    echo -e "${RED}❌ ${e2e_name}: 失败 (exit code: $E2E_EXIT)${NC}"
                fi
            done
        fi
    else
        echo -e "${YELLOW}跳过E2E测试: 需要前后端服务同时运行${NC}"
        SKIP_COUNT=$((SKIP_COUNT + 1))
    fi
fi

# ============================================================
# 5. 测试总结
# ============================================================
print_header "测试总结"

echo ""
echo -e "  测试套件结果:"
echo -e "  ─────────────────────────────────────"
echo -e "  通过: ${GREEN}${PASS_COUNT}${NC}  失败: ${RED}${FAIL_COUNT}${NC}  跳过: ${YELLOW}${SKIP_COUNT}${NC}"
echo ""

if [ "$FAIL_COUNT" -gt 0 ]; then
    echo -e "${RED}⚠️  有测试失败，请检查上面的日志${NC}"
    exit 1
else
    echo -e "${GREEN}🎉 所有测试通过！${NC}"
    exit 0
fi
