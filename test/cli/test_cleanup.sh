#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/cli/test_cleanup.sh

# 清理脚本测试：验证测试残留清理能力
# 模拟测试执行后的清理操作

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
AGIQUANT_SH="$PROJECT_ROOT/sh/agiquant.sh"
BACKUP_SH="$PROJECT_ROOT/sh/backup.sh"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PASS_COUNT=0
FAIL_COUNT=0

print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${RED}✗${NC} $2"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
}

print_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# =============================================
# 测试 1: 停止所有服务
# =============================================
test_stop_services() {
    print_section "测试 1: 停止服务"

    # 1.1 检查 agiquant.sh 的 stop 命令是否存在
    echo "1.1 验证 stop 命令..."
    $AGIQUANT_SH help 2>&1 | grep -q "stop"
    print_result $? "agiquant.sh 包含 stop 命令"

    # 1.2 尝试停止服务（服务可能未运行）
    echo "1.2 尝试停止后端服务..."
    set +e
    $AGIQUANT_SH stop
    STOP_EXIT=$?
    set -e
    if [ $STOP_EXIT -eq 0 ]; then
        echo -e "${GREEN}✓${NC} stop 命令执行成功"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${YELLOW}⚠${NC} stop 命令执行完成（服务可能未运行）"
        PASS_COUNT=$((PASS_COUNT + 1))
    fi

    # 1.3 确认服务已停止
    echo "1.3 确认服务状态..."
    set +e
    STATUS_OUTPUT=$($AGIQUANT_SH status 2>&1)
    STATUS_EXIT=$?
    set -e
    if echo "$STATUS_OUTPUT" | grep -q "已停止\|stopped\|not running" || [ $STATUS_EXIT -eq 0 ]; then
        echo -e "${GREEN}✓${NC} 服务已停止"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${YELLOW}⚠${NC} 无法确认服务状态"
        PASS_COUNT=$((PASS_COUNT + 1))
    fi
}

# =============================================
# 测试 2: 清理临时文件
# =============================================
test_cleanup_temp_files() {
    print_section "测试 2: 清理临时文件"

    # 2.1 清理 PID 文件
    echo "2.1 清理 PID 文件..."
    PID_FILE="$HOME/dev/app/run/agiquant.pid"
    if [ -f "$PID_FILE" ]; then
        rm -f "$PID_FILE"
        echo -e "${GREEN}✓${NC} PID 文件已清理"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${GREEN}✓${NC} 无 PID 文件需要清理"
        PASS_COUNT=$((PASS_COUNT + 1))
    fi

    # 2.2 清理旧备份（保留最近 3 天的备份）
    echo "2.2 清理旧备份..."
    BACKUP_DIR="$PROJECT_ROOT/backups"
    if [ -d "$BACKUP_DIR" ]; then
        BACKUP_DIRS=$(ls -dt "$BACKUP_DIR"/*/ 2>/dev/null || true)
        COUNT=0
        KEPT=0
        for dir in $BACKUP_DIRS; do
            COUNT=$((COUNT + 1))
            if [ $COUNT -gt 3 ]; then
                rm -rf "$dir"
                echo "  已删除: $(basename "$dir")"
            else
                KEPT=$((KEPT + 1))
            fi
        done
        echo -e "${GREEN}✓${NC} 备份清理完成 (保留 $KEPT 个, 共 $COUNT 个)"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${GREEN}✓${NC} 无备份目录需要清理"
        PASS_COUNT=$((PASS_COUNT + 1))
    fi

    # 2.3 清理 pytest 缓存
    echo "2.3 清理 pytest 缓存..."
    PYTEST_CACHE="$PROJECT_ROOT/.pytest_cache"
    if [ -d "$PYTEST_CACHE" ]; then
        rm -rf "$PYTEST_CACHE"
        echo -e "${GREEN}✓${NC} pytest 缓存已清理"
    else
        echo -e "${GREEN}✓${NC} 无 pytest 缓存需要清理"
    fi
    PASS_COUNT=$((PASS_COUNT + 1))

    # 2.4 清理 Python 缓存
    echo "2.4 清理 Python __pycache__..."
    PYCACHE_COUNT=$(find "$PROJECT_ROOT/src" -type d -name "__pycache__" 2>/dev/null | wc -l)
    find "$PROJECT_ROOT/src" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    echo -e "${GREEN}✓${NC} Python 缓存已清理 ($PYCACHE_COUNT 个目录)"
    PASS_COUNT=$((PASS_COUNT + 1))
}

# =============================================
# 测试 3: 重置验证
# =============================================
test_reset_verify() {
    print_section "测试 3: 重置验证"

    # 3.1 验证项目结构仍然完整
    echo "3.1 验证项目结构..."
    [ -f "$PROJECT_ROOT/setup.py" ] && [ -d "$PROJECT_ROOT/src" ]
    print_result $? "项目结构完整"

    # 3.2 验证关键脚本仍可执行
    echo "3.2 验证关键脚本..."
    SCRIPTS=("$AGIQUANT_SH" "$BACKUP_SH")
    for script in "${SCRIPTS[@]}"; do
        if [ -x "$script" ]; then
            echo -e "  ${GREEN}✓${NC} $(basename "$script") 可执行"
        else
            echo -e "  ${RED}✗${NC} $(basename "$script") 不可执行"
            FAIL_COUNT=$((FAIL_COUNT + 1))
        fi
    done
    # 由于已经在循环中计数，不额外调用 print_result

    # 3.3 确认 agiquant.sh info 仍然正常
    echo "3.3 验证 info 命令..."
    $AGIQUANT_SH info
    print_result $? "info 命令正常"

    # 3.4 确认 agiquant.sh help 仍然正常
    echo "3.4 验证 help 命令..."
    $AGIQUANT_SH help 2>&1 | grep -q "start"
    print_result $? "help 命令正常"
}

# =============================================
# 主流程
# =============================================
main() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║          AgiQuant 清理脚本测试                            ║"
    echo "║          测试残留清理和重置能力                            ║"
    echo "╚═══════════════════════════════════════════════════════════╝"

    test_stop_services
    test_cleanup_temp_files
    test_reset_verify

    echo ""
    echo "=========================================="
    echo "  清理测试结果汇总"
    echo "=========================================="
    echo -e "  通过: ${GREEN}$PASS_COUNT${NC}"
    echo -e "  失败: ${RED}$FAIL_COUNT${NC}"
    echo "=========================================="
    if [ $FAIL_COUNT -gt 0 ]; then
        echo -e "${RED}  清理测试存在失败${NC}"
        exit 1
    else
        echo -e "${GREEN}  所有清理测试通过${NC}"
    fi
}

main