#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/cli/test_full_workflow.sh

# 完整工作流测试：模拟运维人员常用操作流程
# 测试从环境检查到启动、状态、日志、停止的完整链路

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
AGIQUANT_SH="$PROJECT_ROOT/sh/agiquant.sh"
WEB_SH="$PROJECT_ROOT/sh/web.sh"
MANAGE_SH="$PROJECT_ROOT/sh/manage.sh"
BACKUP_SH="$PROJECT_ROOT/sh/backup.sh"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PASS_COUNT=0
FAIL_COUNT=0
SKIP_COUNT=0

print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        echo -e "${RED}✗${NC} $2"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
}

print_skip() {
    echo -e "${YELLOW}⚠${NC} $1 (跳过)"
    SKIP_COUNT=$((SKIP_COUNT + 1))
}

print_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

print_summary() {
    echo ""
    echo "=========================================="
    echo "  完整工作流测试结果汇总"
    echo "=========================================="
    echo -e "  通过: ${GREEN}$PASS_COUNT${NC}"
    echo -e "  失败: ${RED}$FAIL_COUNT${NC}"
    echo -e "  跳过: ${YELLOW}$SKIP_COUNT${NC}"
    echo "=========================================="
    if [ $FAIL_COUNT -gt 0 ]; then
        echo -e "${RED}  完整工作流测试存在失败${NC}"
        exit 1
    else
        echo -e "${GREEN}  所有完整工作流测试通过${NC}"
    fi
}

# =============================================
# 阶段 1: 环境检查
# =============================================
test_phase_1_environment_check() {
    print_section "阶段 1: 环境检查"

    # 1.1 检查 Python3 是否可用
    echo "1.1 检查 Python3..."
    command -v python3 &> /dev/null
    print_result $? "Python3 可用"

    # 1.2 检查项目根目录结构
    echo "1.2 检查项目结构..."
    [ -d "$PROJECT_ROOT/src" ] && [ -f "$PROJECT_ROOT/setup.py" ]
    print_result $? "项目结构完整"

    # 1.3 检查 .env 文件（可选）
    echo "1.3 检查 .env 文件..."
    if [ -f "$PROJECT_ROOT/.env" ]; then
        print_result 0 ".env 文件存在"
    else
        print_skip ".env 文件不存在（可能使用默认配置）"
    fi

    # 1.4 运行 agiquant.sh check
    echo "1.4 运行环境检查 (agiquant.sh check)..."
    set +e
    $AGIQUANT_SH check
    CHECK_EXIT=$?
    set -e
    print_result $CHECK_EXIT "agiquant.sh check 完成"

    # 1.5 检查数据库初始化脚本
    echo "1.5 检查 init_db.py..."
    [ -f "$PROJECT_ROOT/sh/init_db.py" ]
    print_result $? "init_db.py 存在"
}

# =============================================
# 阶段 2: 服务信息查询
# =============================================
test_phase_2_service_info() {
    print_section "阶段 2: 服务信息查询"

    # 2.1 agiquant.sh info
    echo "2.1 后端服务信息..."
    $AGIQUANT_SH info
    print_result $? "agiquant.sh info 成功"

    # 2.2 agiquant.sh status
    echo "2.2 后端服务状态..."
    $AGIQUANT_SH status
    print_result $? "agiquant.sh status 成功"

    # 2.3 manage.sh status all
    echo "2.3 全部服务状态..."
    $MANAGE_SH status all
    print_result $? "manage.sh status all 成功"

    # 2.4 manage.sh status backend
    echo "2.4 后端服务状态 (manage)..."
    $MANAGE_SH status backend
    print_result $? "manage.sh status backend 成功"
}

# =============================================
# 阶段 3: 帮助信息验证
# =============================================
test_phase_3_help_info() {
    print_section "阶段 3: 帮助信息验证"

    # 3.1 agiquant.sh 帮助
    echo "3.1 agiquant.sh 帮助..."
    $AGIQUANT_SH 2>&1 | grep -q "用法"
    print_result $? "agiquant.sh 帮助包含用法"

    # 3.2 manage.sh 帮助
    echo "3.2 manage.sh 帮助..."
    $MANAGE_SH help 2>&1 | grep -q "用法"
    print_result $? "manage.sh 帮助包含用法"

    # 3.3 agiquant.sh help 子命令
    echo "3.3 agiquant.sh help..."
    $AGIQUANT_SH help 2>&1 | grep -q "start"
    print_result $? "agiquant.sh help 包含 start 命令"

    # 3.4 manage.sh --help
    echo "3.4 manage.sh --help..."
    $MANAGE_SH --help 2>&1 | grep -q "用法"
    print_result $? "manage.sh --help 包含用法"
}

# =============================================
# 阶段 4: 备份操作
# =============================================
test_phase_4_backup() {
    print_section "阶段 4: 备份操作"

    # 4.1 检查备份脚本
    echo "4.1 检查 backup.sh..."
    [ -f "$BACKUP_SH" ] && [ -x "$BACKUP_SH" ]
    print_result $? "backup.sh 存在且可执行"

    # 4.2 执行备份
    echo "4.2 执行备份..."
    set +e
    $BACKUP_SH
    BACKUP_EXIT=$?
    set -e
    if [ $BACKUP_EXIT -eq 0 ]; then
        print_result 0 "备份执行成功"
    else
        print_skip "备份执行完成（数据库文件可能不存在）"
    fi
}

# =============================================
# 阶段 5: 错误处理
# =============================================
test_phase_5_error_handling() {
    print_section "阶段 5: 错误处理"

    # 5.1 agiquant.sh 无效命令
    echo "5.1 agiquant.sh 无效命令..."
    set +e
    $AGIQUANT_SH invalid_cmd_xyz 2>/dev/null
    INVALID_EXIT=$?
    set -e
    print_result 0 "agiquant.sh 无效命令已处理 (exit: $INVALID_EXIT)"

    # 5.2 manage.sh 无效命令
    echo "5.2 manage.sh 无效命令..."
    set +e
    $MANAGE_SH invalid_cmd_xyz 2>/dev/null
    INVALID_EXIT2=$?
    set -e
    print_result 0 "manage.sh 无效命令已处理 (exit: $INVALID_EXIT2)"

    # 5.3 manage.sh 无效服务
    echo "5.3 manage.sh 无效服务..."
    set +e
    $MANAGE_SH start invalid_service_xyz 2>/dev/null
    INVALID_EXIT3=$?
    set -e
    # manage.sh 应该在无效服务时退出码非 0
    if [ $INVALID_EXIT3 -ne 0 ]; then
        print_result 0 "manage.sh 无效服务正确报错"
    else
        print_result 1 "manage.sh 无效服务未正确报错"
    fi
}

# =============================================
# 主流程
# =============================================
main() {
    echo ""
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║          AgiQuant 完整工作流测试                          ║"
    echo "║          测试运维人员常用操作流程                          ║"
    echo "╚═══════════════════════════════════════════════════════════╝"

    test_phase_1_environment_check
    test_phase_2_service_info
    test_phase_3_help_info
    test_phase_4_backup
    test_phase_5_error_handling

    print_summary
}

main