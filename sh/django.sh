#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/django.sh

# AgiQuant Django Admin 管理脚本
# 用法: ./sh/django.sh {命令} [参数]

set -e

# ==================== 配置 ====================
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ADMIN_DIR="$PROJECT_ROOT/src/admin"
MANAGE_PY="$ADMIN_DIR/manage.py"

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

info() { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; }

# ==================== 检查 ====================

check_django() {
    if [ ! -f "$MANAGE_PY" ]; then
        error "Django 管理文件不存在: $MANAGE_PY"
        exit 1
    fi
}

# ==================== 命令实现 ====================

# 1. 数据库迁移
cmd_makemigrations() {
    check_django
    cd "$ADMIN_DIR"
    info "生成迁移文件..."
    python $MANAGE_PY makemigrations "$@"
    success "迁移文件生成完成"
}

cmd_migrate() {
    check_django
    cd "$ADMIN_DIR"
    info "执行数据库迁移..."
    python $MANAGE_PY migrate "$@"
    success "迁移完成"
}

cmd_showmigrations() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY showmigrations "$@"
}

cmd_sqlmigrate() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY sqlmigrate "$@"
}

# 2. 用户管理
cmd_createsuperuser() {
    check_django
    cd "$ADMIN_DIR"
    info "创建超级管理员..."
    python $MANAGE_PY createsuperuser "$@"
    success "创建完成"
}

cmd_changepassword() {
    check_django
    cd "$ADMIN_DIR"
    info "修改用户密码..."
    python $MANAGE_PY changepassword "$@"
    success "密码修改完成"
}

# 3. 服务器运行
cmd_runserver() {
    check_django
    cd "$ADMIN_DIR"
    PORT="${1:-8001}"
    info "启动 Django 开发服务器 (端口: $PORT)..."
    python $MANAGE_PY runserver "0.0.0.0:$PORT"
}

cmd_runserver_plus() {
    check_django
    cd "$ADMIN_DIR"
    PORT="${1:-8001}"
    info "启动 Django 开发服务器 (django-extensions, 端口: $PORT)..."
    python $MANAGE_PY runserver_plus "0.0.0.0:$PORT"
}

# 4. 交互式 Shell
cmd_shell() {
    check_django
    cd "$ADMIN_DIR"
    info "启动 Django Shell..."
    python $MANAGE_PY shell "$@"
}

cmd_shell_plus() {
    check_django
    cd "$ADMIN_DIR"
    info "启动 Django Shell Plus (django-extensions)..."
    python $MANAGE_PY shell_plus "$@"
}

# 5. 静态文件
cmd_collectstatic() {
    check_django
    cd "$PROJECT_ROOT"
    info "收集静态文件..."
    PYTHONPATH=. python $MANAGE_PY collectstatic --noinput "$@"
    success "静态文件收集完成"
}

cmd_findstatic() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY findstatic "$@"
}

# 6. 数据库管理
cmd_dbshell() {
    check_django
    cd "$ADMIN_DIR"
    info "连接数据库..."
    python $MANAGE_PY dbshell "$@"
}

cmd_reset_db() {
    check_django
    cd "$ADMIN_DIR"
    warn "此操作将删除所有数据！"
    read -p "确认删除所有数据？(yes/no): " confirm
    if [ "$confirm" = "yes" ]; then
        python $MANAGE_PY flush "$@"
        success "数据已清空"
    else
        info "操作已取消"
    fi
}

# 7. 项目检查
cmd_check() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY check "$@"
    success "检查通过"
}

cmd_validate() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY validate "$@"
}

# 8. 测试
cmd_test() {
    check_django
    cd "$ADMIN_DIR"
    info "运行测试..."
    python $MANAGE_PY test "$@"
}

cmd_test_coverage() {
    check_django
    cd "$ADMIN_DIR"
    info "运行测试并生成覆盖率报告..."
    python $MANAGE_PY test "$@" --cov=.
    success "覆盖率报告生成完成"
}

# 9. URL 路由
cmd_show_urls() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY show_urls "$@"
}

# 10. 创建应用/模型
cmd_startapp() {
    check_django
    cd "$ADMIN_DIR"
    if [ -z "$1" ]; then
        error "请指定应用名称: ./sh/django.sh startapp <app_name>"
        exit 1
    fi
    python $MANAGE_PY startapp "$@"
    success "应用创建完成"
}

# 11. 导出数据
cmd_dumpdata() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY dumpdata "$@"
}

# 12. 导入数据
cmd_loaddata() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY loaddata "$@"
}

# 13. 发送测试邮件
cmd_sendtestemail() {
    check_django
    cd "$ADMIN_DIR"
    python $MANAGE_PY sendtestemail "$@"
}

# 14. 创建迁移文件并执行
cmd_makemigrate() {
    check_django
    cd "$ADMIN_DIR"
    info "生成迁移文件..."
    python $MANAGE_PY makemigrations "$@"
    success "迁移文件生成完成"
    info "执行迁移..."
    python $MANAGE_PY migrate "$@"
    success "迁移完成"
}

# 15. 查看帮助
cmd_help() {
    echo ""
    echo "AgiQuant Django Admin 管理脚本"
    echo ""
    echo "用法: ./sh/django.sh {命令} [参数]"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  📦 数据库迁移"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  makemigrations [app]  生成迁移文件"
    echo "  migrate [app]         执行数据库迁移"
    echo "  showmigrations [app]  查看迁移状态"
    echo "  sqlmigrate <app> <id> 查看迁移的SQL语句"
    echo "  makemigrate [app]     生成并执行迁移"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  👤 用户管理"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  createsuperuser       创建超级管理员"
    echo "  changepassword <user> 修改用户密码"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  🌐 服务器运行"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  runserver [port]      启动开发服务器 (默认: 8001)"
    echo "  runserver_plus [port] 启动开发服务器 (django-extensions)"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  💻 交互式 Shell"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  shell                 启动 Django Shell"
    echo "  shell_plus            启动 Django Shell Plus"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  📁 静态文件"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  collectstatic         收集静态文件"
    echo "  findstatic <file>     查找静态文件路径"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  🗄️  数据库管理"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  dbshell               连接数据库命令行"
    echo "  reset_db              清空数据库 (需确认)"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  🔍 项目检查"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  check                 检查项目"
    echo "  validate              验证模型"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  🧪 测试"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  test [app]            运行测试"
    echo "  test_coverage [app]   运行测试并生成覆盖率报告"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  📍 其他"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  show_urls             显示所有 URL 路由"
    echo "  startapp <name>       创建新应用"
    echo "  dumpdata [app]        导出数据 (JSON)"
    echo "  loaddata <fixture>    导入数据 (JSON)"
    echo "  sendtestemail <email> 发送测试邮件"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  📖 帮助"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  help                  显示帮助信息"
    echo ""
    echo "示例:"
    echo "  ./sh/django.sh makemigrations          # 生成迁移文件"
    echo "  ./sh/django.sh migrate                 # 执行迁移"
    echo "  ./sh/django.sh createsuperuser         # 创建管理员"
    echo "  ./sh/django.sh runserver               # 启动开发服务器"
    echo "  ./sh/django.sh shell_plus              # 进入 Shell Plus"
    echo "  ./sh/django.sh test apps.core          # 测试指定应用"
    echo "  ./sh/django.sh makemigrate             # 生成并执行迁移"
    echo "  ./sh/django.sh showmigrations          # 查看迁移状态"
    echo "  ./sh/django.sh dumpdata > backup.json  # 导出数据备份"
    echo ""
}

# ==================== 主入口 ====================
case "$1" in
    makemigrations)   shift; cmd_makemigrations "$@" ;;
    migrate)          shift; cmd_migrate "$@" ;;
    showmigrations)   shift; cmd_showmigrations "$@" ;;
    sqlmigrate)       shift; cmd_sqlmigrate "$@" ;;
    makemigrate)      shift; cmd_makemigrate "$@" ;;

    createsuperuser)  shift; cmd_createsuperuser "$@" ;;
    changepassword)   shift; cmd_changepassword "$@" ;;

    runserver)        shift; cmd_runserver "$@" ;;
    runserver_plus)   shift; cmd_runserver_plus "$@" ;;

    shell)            shift; cmd_shell "$@" ;;
    shell_plus)       shift; cmd_shell_plus "$@" ;;

    collectstatic)    shift; cmd_collectstatic "$@" ;;
    findstatic)       shift; cmd_findstatic "$@" ;;

    dbshell)          shift; cmd_dbshell "$@" ;;
    reset_db)         shift; cmd_reset_db "$@" ;;

    check)            shift; cmd_check "$@" ;;
    validate)         shift; cmd_validate "$@" ;;

    test)             shift; cmd_test "$@" ;;
    test_coverage)    shift; cmd_test_coverage "$@" ;;

    show_urls)        shift; cmd_show_urls "$@" ;;
    startapp)         shift; cmd_startapp "$@" ;;
    dumpdata)         shift; cmd_dumpdata "$@" ;;
    loaddata)         shift; cmd_loaddata "$@" ;;
    sendtestemail)    shift; cmd_sendtestemail "$@" ;;

    help|--help|-h)   cmd_help ;;
    *)                cmd_help ;;
esac