#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/add_web_headers.sh

# ============================================================
# 为 src/web 目录下的代码文件添加文件头注释
# 支持文件类型: .js, .ts, .vue, .scss, .css, .html
# 用法: ./sh/add_web_headers.sh [--dry-run]
# ============================================================

set -e

# ==================== 颜色输出 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

info() { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; }
header() { echo -e "${CYAN}▶${NC} $1"; }

# ==================== 配置 ====================
DRY_RUN=false
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
WEB_DIR="$PROJECT_ROOT/src/web"
YEAR=$(date +%Y)

# ==================== 参数解析 ====================
while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run) DRY_RUN=true; shift ;;
        -h|--help) 
            echo "用法: $0 [--dry-run]"
            echo "  --dry-run  仅预览，不实际修改文件"
            exit 0
            ;;
        *) shift ;;
    esac
done

# ==================== 文件头模板 ====================
get_comment_style() {
    local ext="$1"
    case "$ext" in
        .vue) echo "html" ;;
        .html) echo "html" ;;
        .scss) echo "css" ;;
        .css) echo "css" ;;
        .js) echo "js" ;;
        .ts) echo "js" ;;
        .json) echo "js" ;;
        *) echo "js" ;;
    esac
}

get_header_template() {
    local file="$1"
    local rel_path="${file#$PROJECT_ROOT/}"
    local ext="${file##*.}"
    local style=$(get_comment_style ".$ext")
    
    # 检查文件是否已有 SPDX 头
    if head -20 "$file" 2>/dev/null | grep -q "SPDX-FileCopyrightText"; then
        return 1
    fi
    
    case "$style" in
        html)
            cat <<EOF
<!-- File: $rel_path -->
EOF
            ;;
        css)
            cat <<EOF
/* File: $rel_path */
EOF
            ;;
        js)
            cat <<EOF
// File: $rel_path
EOF
            ;;
        *)
            cat <<EOF
// File: $rel_path
EOF
            ;;
    esac
}

# ==================== 文件处理 ====================
process_file() {
    local file="$1"
    local ext="${file##*.}"
    local filename=$(basename "$file")
    
    # 检查文件类型
    case "$ext" in
        js|ts|vue|scss|css|html|json) ;;
        *) return 0 ;;
    esac
    
    # 检查是否已有文件头（SPDX或File:）
    if head -10 "$file" 2>/dev/null | grep -qE "SPDX-FileCopyrightText|File: "; then
        return 0
    fi
    
    # 跳过空文件
    if [ ! -s "$file" ]; then
        return 0
    fi
    
    local header=$(get_header_template "$file")
    if [ $? -ne 0 ]; then
        return 0
    fi
    
    if [ "$DRY_RUN" = true ]; then
        echo "[DRY RUN] 将添加头到: $file"
        echo "$header"
        echo "---"
        return 0
    fi
    
    # 备份并写入
    local temp_file=$(mktemp)
    echo "$header" > "$temp_file"
    echo "" >> "$temp_file"
    cat "$file" >> "$temp_file"
    mv "$temp_file" "$file"
    
    success "已添加头: $file"
}

# ==================== 主函数 ====================
main() {
    header "AgiQuant Web 文件头添加工具"
    echo "项目根目录: $PROJECT_ROOT"
    echo "Web目录: $WEB_DIR"
    echo "年份: $YEAR"
    echo "模式: $([ "$DRY_RUN" = true ] && echo "预览模式 (--dry-run)" || echo "执行模式")"
    echo ""
    
    if [ ! -d "$WEB_DIR" ]; then
        error "Web目录不存在: $WEB_DIR"
        exit 1
    fi
    
    # 统计文件数量
    total_files=$(find "$WEB_DIR/src" -type f \( -name "*.vue" -o -name "*.ts" -o -name "*.js" -o -name "*.scss" -o -name "*.css" -o -name "*.html" \) ! -path "*/node_modules/*" ! -path "*/.vite/*" ! -path "*/dist/*" 2>/dev/null | wc -l)
    header "找到 $total_files 个文件待处理"
    echo ""
    
    # 处理文件
    processed=0
    skipped=0
    
    find "$WEB_DIR/src" -type f \( -name "*.vue" -o -name "*.ts" -o -name "*.js" -o -name "*.scss" -o -name "*.css" -o -name "*.html" \) ! -path "*/node_modules/*" ! -path "*/.vite/*" ! -path "*/dist/*" 2>/dev/null | while read -r file; do
        if process_file "$file"; then
            if [ "$DRY_RUN" = true ]; then
                processed=$((processed + 1))
            else
                processed=$((processed + 1))
            fi
        else
            skipped=$((skipped + 1))
        fi
    done
    
    echo ""
    if [ "$DRY_RUN" = true ]; then
        header "预览完成！如需实际执行，请移除 --dry-run 参数"
    else
        success "完成！已处理 $processed 个文件，跳过 $skipped 个文件"
    fi
}

main