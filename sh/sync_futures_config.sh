#!/bin/bash
# ============================================================
# AgiQuant 期货配置同步脚本
# 从 openctp 数据中心同步主力合约的保证金和手续费配置
#
# 用法:
#   ./sh/sync_futures_config.sh           # 正式同步
#   ./sh/sync_futures_config.sh --dry-run # 试运行（预览变更）
#
# 定时任务（每个交易日 8:00 执行）:
#   0 8 * * 1-5 cd /home/liebin/dev/git/agiquant && sh/sync_futures_config.sh >> /home/liebin/dev/app/logs/sync_futures.log 2>&1
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LOG_FILE="${HOME}/dev/app/logs/sync_futures.log"

mkdir -p "$(dirname "$LOG_FILE")"

echo "========================================"
echo "期货配置同步开始: $(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================"

cd "$PROJECT_DIR"

# 激活虚拟环境（如果存在）
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

python -m src.config.openctp_dc_sync "$@"

EXIT_CODE=$?
echo "同步结束: $(date '+%Y-%m-%d %H:%M:%S') (exit=$EXIT_CODE)"
echo ""
exit $EXIT_CODE
