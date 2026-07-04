#!/bin/bash
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: agiquant-cli.sh
# 相对路径: sh/agiquant-cli.sh
# 功能: AgiQuant CLI 工具统一入口，封装 kline / quote / backtest 命令

set -e

# ==================== 配置 ====================
APP_NAME="agiquant-cli"
APP_VERSION="5.3.0"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

info()  { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warn()  { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; }
header() { echo -e "\n${CYAN}${BOLD}━━━ $1 ━━━${NC}\n"; }

# ==================== 环境检查 ====================

check_python() {
    if ! command -v python3 &> /dev/null; then
        error "Python3 未安装"
        return 1
    fi
    local py_version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    local py_major=$(python3 -c 'import sys; print(sys.version_info.major)')
    local py_minor=$(python3 -c 'import sys; print(sys.version_info.minor)')

    if [ "$py_major" -lt 3 ] || ([ "$py_major" -eq 3 ] && [ "$py_minor" -lt 10 ]); then
        error "Python 版本过低: $py_version (需要 3.10+)"
        return 1
    fi
    return 0
}

# 激活虚拟环境（如果存在）
activate_venv() {
    if [ -n "$VIRTUAL_ENV" ]; then
        return 0
    fi
    if [ -f "$PROJECT_ROOT/.venv/bin/activate" ]; then
        source "$PROJECT_ROOT/.venv/bin/activate"
    elif [ -f "$PROJECT_ROOT/venv/bin/activate" ]; then
        source "$PROJECT_ROOT/venv/bin/activate"
    fi
}

# 执行 CLI 命令（统一起点，保证路径和环境变量正确）
_run_cli() {
    cd "$PROJECT_ROOT"
    activate_venv
    python3 -m src.cli.main "$@"
}

# 检查依赖模块是否可导入
_check_import() {
    cd "$PROJECT_ROOT"
    python3 -c "
import os
os.environ.setdefault('AITRADING_MASTER_KEY', 'cli-mode-key')
os.environ.setdefault('ENABLE_HEALTH_CHECK', '0')
os.environ.setdefault('JWT_SECRET', 'cli-mode-secret')
os.environ.setdefault('DATABASE_URL', 'sqlite:///data/agiquant.db')
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from src.cli.main import main
print('OK')
" 2>/dev/null
}

_guess_exchange() {
    local symbol="$1"

    # 1) zs_ 开头 → 指数
    if [[ "$symbol" =~ ^zs_ ]]; then
        echo "${symbol}.IDX"
        return 0
    fi

    # 2) 纯数字 6 位 → 股票
    if [[ "$symbol" =~ ^[0-9]{6}$ ]]; then
        case "${symbol:0:3}" in
            000|001|002|003|300|301)
                echo "${symbol}.SZ" ; return 0 ;;
            600|601|603|605|688|689)
                echo "${symbol}.SH" ; return 0 ;;
            920)
                echo "${symbol}.BJ" ; return 0 ;;
        esac
        echo "${symbol}.SZ"
        return 0
    fi

    # 3) 期货代码（含或不含数字）→ 不添加交易所，交给 Python 处理
    #    Python 端 _normalize_kline_symbol() 会：
    #    - jm → 解析为主力合约
    #    - jm00 → 加权指数
    #    - jm09 → 展开月份缩写
    #    - jm2609 → 补全交易所
    echo "$symbol"
    return 0
}

# ==================== K线数据查询 ====================

cmd_kline() {
    check_python || exit 1

    local symbol=""
    local symbols=""
    local frequency="1d"
    local start_date=""
    local end_date=""
    local limit=""
    local format="table"
    local head_n=""
    local tail_n=""
    local fields=""

    # 预设快捷方式
    # 注: 裸品种代码（如 jm, rb）→ Python 端自动解析为当前主力合约
    #      品种+00       （如 jm00, rb00）→ 价格加权指数，保持不展开
    #      品种+月份     （如 jm09, rb10）→ Python 端展开为完整合约代码
    case "${1:-}" in
        # ---- 上期所 SHFE ----
        rb)    symbol="rb" ; shift ;;     # 螺纹钢 → 主力合约
        rb00)  symbol="rb00" ; shift ;;   # 螺纹钢加权指数
        au)    symbol="au" ; shift ;;     # 沪金
        au00)  symbol="au00" ; shift ;;
        ag)    symbol="ag" ; shift ;;     # 沪银
        ag00)  symbol="ag00" ; shift ;;
        cu)    symbol="cu" ; shift ;;     # 沪铜
        cu00)  symbol="cu00" ; shift ;;
        al)    symbol="al" ; shift ;;     # 沪铝
        al00)  symbol="al00" ; shift ;;
        zn)    symbol="zn" ; shift ;;     # 沪锌
        zn00)  symbol="zn00" ; shift ;;
        ni)    symbol="ni" ; shift ;;     # 沪镍
        ni00)  symbol="ni00" ; shift ;;
        sn)    symbol="sn" ; shift ;;     # 沪锡
        sn00)  symbol="sn00" ; shift ;;
        pb)    symbol="pb" ; shift ;;     # 沪铅
        pb00)  symbol="pb00" ; shift ;;
        ru)    symbol="ru" ; shift ;;     # 橡胶
        ru00)  symbol="ru00" ; shift ;;
        fu)    symbol="fu" ; shift ;;     # 燃油
        fu00)  symbol="fu00" ; shift ;;
        bu)    symbol="bu" ; shift ;;     # 沥青
        bu00)  symbol="bu00" ; shift ;;
        hc)    symbol="hc" ; shift ;;     # 热卷
        hc00)  symbol="hc00" ; shift ;;
        ss)    symbol="ss" ; shift ;;     # 不锈钢
        ss00)  symbol="ss00" ; shift ;;
        sp)    symbol="sp" ; shift ;;     # 纸浆
        sp00)  symbol="sp00" ; shift ;;
        wr)    symbol="wr" ; shift ;;     # 线材
        wr00)  symbol="wr00" ; shift ;;
        ao)    symbol="ao" ; shift ;;     # 氧化铝
        ao00)  symbol="ao00" ; shift ;;
        br)    symbol="br" ; shift ;;     # 丁二烯橡胶
        br00)  symbol="br00" ; shift ;;

        # ---- 大商所 DCE ----
        m)     symbol="m" ; shift ;;      # 豆粕
        m00)   symbol="m00" ; shift ;;
        i)     symbol="i" ; shift ;;      # 铁矿石
        i00)   symbol="i00" ; shift ;;
        j)     symbol="j" ; shift ;;      # 焦炭
        j00)   symbol="j00" ; shift ;;
        jm)    symbol="jm" ; shift ;;     # 焦煤
        jm00)  symbol="jm00" ; shift ;;
        p)     symbol="p" ; shift ;;      # 棕榈油
        p00)   symbol="p00" ; shift ;;
        y)     symbol="y" ; shift ;;      # 豆油
        y00)   symbol="y00" ; shift ;;
        a)     symbol="a" ; shift ;;      # 豆一
        a00)   symbol="a00" ; shift ;;
        c)     symbol="c" ; shift ;;      # 玉米
        c00)   symbol="c00" ; shift ;;
        cs)    symbol="cs" ; shift ;;     # 淀粉
        cs00)  symbol="cs00" ; shift ;;
        eb)    symbol="eb" ; shift ;;     # 苯乙烯
        eb00)  symbol="eb00" ; shift ;;
        eg)    symbol="eg" ; shift ;;     # 乙二醇
        eg00)  symbol="eg00" ; shift ;;
        fb)    symbol="fb" ; shift ;;     # 纤维板
        fb00)  symbol="fb00" ; shift ;;
        bb)    symbol="bb" ; shift ;;     # 胶合板
        bb00)  symbol="bb00" ; shift ;;
        l)     symbol="l" ; shift ;;      # 塑料
        l00)   symbol="l00" ; shift ;;
        pp)    symbol="pp" ; shift ;;     # 聚丙烯
        pp00)  symbol="pp00" ; shift ;;
        v)     symbol="v" ; shift ;;      # PVC
        v00)   symbol="v00" ; shift ;;
        pg)    symbol="pg" ; shift ;;     # 液化气
        pg00)  symbol="pg00" ; shift ;;
        lh)    symbol="lh" ; shift ;;     # 生猪
        lh00)  symbol="lh00" ; shift ;;
        rr)    symbol="rr" ; shift ;;     # 粳米
        rr00)  symbol="rr00" ; shift ;;
        jd)    symbol="jd" ; shift ;;     # 鸡蛋
        jd00)  symbol="jd00" ; shift ;;

        # ---- 郑商所 CZCE ----
        MA)    symbol="MA" ; shift ;;     # 甲醇
        MA00)  symbol="MA00" ; shift ;;
        TA)    symbol="TA" ; shift ;;     # PTA
        TA00)  symbol="TA00" ; shift ;;
        RM|rm) symbol="RM" ; shift ;;     # 菜粕
        RM00)  symbol="RM00" ; shift ;;
        FG|fg) symbol="FG" ; shift ;;     # 玻璃
        FG00)  symbol="FG00" ; shift ;;
        SA|sa) symbol="SA" ; shift ;;     # 纯碱
        SA00)  symbol="SA00" ; shift ;;
        SR|sr) symbol="SR" ; shift ;;     # 白糖
        SR00)  symbol="SR00" ; shift ;;
        CF|cf) symbol="CF" ; shift ;;     # 棉花
        CF00)  symbol="CF00" ; shift ;;
        OI|oi) symbol="OI" ; shift ;;     # 菜油
        OI00)  symbol="OI00" ; shift ;;
        PF|pf) symbol="PF" ; shift ;;     # 短纤
        PF00)  symbol="PF00" ; shift ;;
        UR|ur) symbol="UR" ; shift ;;     # 尿素
        UR00)  symbol="UR00" ; shift ;;
        AP|ap) symbol="AP" ; shift ;;     # 苹果
        AP00)  symbol="AP00" ; shift ;;
        CJ|cj) symbol="CJ" ; shift ;;     # 红枣
        CJ00)  symbol="CJ00" ; shift ;;
        CY|cy) symbol="CY" ; shift ;;     # 棉纱
        CY00)  symbol="CY00" ; shift ;;
        PK|pk) symbol="PK" ; shift ;;     # 花生
        PK00)  symbol="PK00" ; shift ;;
        SF|sf) symbol="SF" ; shift ;;     # 硅铁
        SF00)  symbol="SF00" ; shift ;;
        SM|sm) symbol="SM" ; shift ;;     # 锰硅
        SM00)  symbol="SM00" ; shift ;;
        PX|px) symbol="PX" ; shift ;;     # 对二甲苯
        PX00)  symbol="PX00" ; shift ;;
        SH|sh) symbol="SH" ; shift ;;     # 棉纱（注：sh 在郑商所是棉纱）
        SH00)  symbol="SH00" ; shift ;;

        # ---- 中金所 CFFEX ----
        IF)    symbol="IF" ; shift ;;     # 沪深300
        IF00)  symbol="IF00" ; shift ;;
        IC)    symbol="IC" ; shift ;;     # 中证500
        IC00)  symbol="IC00" ; shift ;;
        IH)    symbol="IH" ; shift ;;     # 上证50
        IH00)  symbol="IH00" ; shift ;;
        IM)    symbol="IM" ; shift ;;     # 中证1000
        IM00)  symbol="IM00" ; shift ;;
        T)     symbol="T" ; shift ;;      # 10年国债
        T00)   symbol="T00" ; shift ;;
        TF)    symbol="TF" ; shift ;;     # 5年国债
        TF00)  symbol="TF00" ; shift ;;
        TL)    symbol="TL" ; shift ;;     # 30年国债
        TL00)  symbol="TL00" ; shift ;;
        TS)    symbol="TS" ; shift ;;     # 2年国债
        TS00)  symbol="TS00" ; shift ;;

        # ---- 能源中心 INE ----
        sc)    symbol="sc" ; shift ;;     # 原油
        sc00)  symbol="sc00" ; shift ;;
        lu)    symbol="lu" ; shift ;;     # 低硫燃油
        lu00)  symbol="lu00" ; shift ;;
        nr)    symbol="nr" ; shift ;;     # 20号胶
        nr00)  symbol="nr00" ; shift ;;
        bc)    symbol="bc" ; shift ;;     # 国际铜
        bc00)  symbol="bc00" ; shift ;;
        ec)    symbol="ec" ; shift ;;     # 集运指数
        ec00)  symbol="ec00" ; shift ;;

        # ---- 广期所 GFEX ----
        si)    symbol="si" ; shift ;;     # 工业硅
        si00)  symbol="si00" ; shift ;;
        lc)    symbol="lc" ; shift ;;     # 碳酸锂
        lc00)  symbol="lc00" ; shift ;;

        # ---- 股票/ETF ----
        sz50|510050)
            symbol="510050.SH" ; shift ;;
        hs300|510300)
            symbol="510300.SH" ; shift ;;
        zz500|510500)
            symbol="510500.SH" ; shift ;;
        cyb|159915)
            symbol="159915.SZ" ; shift ;;
        kc50|588000)
            symbol="588000.SH" ; shift ;;
        pingan|000001)
            symbol="000001.SZ" ; shift ;;
        maotai|600519)
            symbol="600519.SH" ; shift ;;
        wly|000858)
            symbol="000858.SZ" ; shift ;;
        zsyh|600036)
            symbol="600036.SH" ; shift ;;
        zgpa|601318)
            symbol="601318.SH" ; shift ;;
        byd|002594)
            symbol="002594.SZ" ; shift ;;
        ndsd|300750)
            symbol="300750.SZ" ; shift ;;
        zs|zs_000001)
            symbol="zs_000001.IDX" ; shift ;;

        # ---- 指数 ----
        shzs)
            symbol="zs_000001.IDX" ; shift ;;
        szcz)
            symbol="zs_399001.IDX" ; shift ;;
        cybz)
            symbol="zs_399006.IDX" ; shift ;;
    esac

    # 解析参数
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -s|--symbol)
                symbol="$2"; shift 2 ;;
            --symbols)
                symbols="$2"; shift 2 ;;
            -f|--frequency)
                frequency="$2"; shift 2 ;;
            --start)
                start_date="$2"; shift 2 ;;
            --end)
                end_date="$2"; shift 2 ;;
            -n|--limit)
                limit="$2"; shift 2 ;;
            --format)
                format="$2"; shift 2 ;;
            --head)
                head_n="$2"; shift 2 ;;
            --tail)
                tail_n="$2"; shift 2 ;;
            --fields)
                fields="$2"; shift 2 ;;
            -h|--help)
                show_kline_help
                return 0 ;;
            *)
                # 如果还没设置 symbol 且参数不像选项，当作 symbol
                if [ -z "$symbol" ] && [[ ! "$1" =~ ^- ]]; then
                    symbol="$1"
                else
                    warn "未知参数: $1"
                fi
                shift ;;
        esac
    done

    # 智能补全交易所后缀（如果 symbol 没有 . 分隔符）
    if [ -n "$symbol" ] && [[ ! "$symbol" =~ \. ]]; then
        symbol=$(_guess_exchange "$symbol")
    fi

    if [ -z "$symbol" ] && [ -z "$symbols" ]; then
        error "请指定品种代码（-s / --symbol 或 --symbols）"
        echo ""
        show_kline_help
        return 1
    fi

    # 构建命令
    local cmd_args=("kline")
    if [ -n "$symbols" ]; then
        cmd_args+=("--symbols" "$symbols")
    elif [ -n "$symbol" ]; then
        cmd_args+=("-s" "$symbol")
    fi
    [ -n "$frequency" ]  && cmd_args+=("-f" "$frequency")
    [ -n "$start_date" ]  && cmd_args+=("--start" "$start_date")
    [ -n "$end_date" ]    && cmd_args+=("--end" "$end_date")
    [ -n "$limit" ]       && cmd_args+=("--limit" "$limit")
    [ -n "$format" ]      && cmd_args+=("--format" "$format")
    [ -n "$head_n" ]      && cmd_args+=("--head" "$head_n")
    [ -n "$tail_n" ]      && cmd_args+=("--tail" "$tail_n")
    [ -n "$fields" ]      && cmd_args+=("--fields" "$fields")

    _run_cli "${cmd_args[@]}"
}

show_kline_help() {
    echo "用法: $0 kline <品种|预设> [选项]"
    echo ""
    echo "预设快捷品种（无需输入完整代码+交易所后缀）:"
    echo "  上期所: rb au ag cu al zn ni sn pb ru fu bu hc ss sp wr ao br"
    echo "  大商所: m  i  j  jm p  y  a  c  cs eb eg fb bb l  pp v  pg lh rr jd"
    echo "  郑商所: MA TA RM FG SA SR CF OI PF UR AP CJ CY PK SF SM PX SH"
    echo "  中金所: IF IC IH IM T  TF TL TS"
    echo "  能源中心: sc lu nr bc ec"
    echo "  广期所: si lc"
    echo "  股票/ETF: sz50 hs300 zz500 cyb kc50 pingan maotai wly zsyh zgpa byd ndsd zs"
    echo ""
    echo "  也可以输入品种代码（不区分大小写），自动补全交易所后缀。"
    echo "  如：jm09 → jm09.DCE, RM09 → RM09.CZCE, 600000 → 600000.SH"
    echo ""
    echo "选项:"
    echo "  -s, --symbol CODE     完整品种代码（如 rb00.SHFE）"
    echo "  --symbols S1,S2,...   批量查询多个品种（逗号分隔）"
    echo "  -f, --frequency FREQ  K线周期: 1d/1w/1M/3M/1Y(日周月季年)"
    echo "                         1m/5m/15m/30m/1h/4h/8h/12h(分时级)"
    echo "  --start DATE          开始日期，如 2026-01-01"
    echo "  --end DATE            结束日期"
    echo "  -n, --limit N         显示最近N条"
    echo "  --format FORMAT       输出格式: table/json/csv"
    echo "  --head N              仅显示前N行"
    echo "  --tail N              仅显示后N行"
    echo "  --fields FLDS         指定输出字段（逗号分隔）"
    echo ""
    echo "数据源说明:"
    echo "  日线/周线/月线  → 本地CSV数据（快速）"
    echo "  分钟线/小时线  → 期货: tqsdk → akshare  股票/ETF: akshare"
    echo ""
    echo "示例:"
    echo "  $0 kline rb -n 10                        # 螺纹钢最近10条日K线"
    echo "  $0 kline jm09 -n 5                       # 焦煤09合约最近5条"
    echo "  $0 kline au00 -f 1h --limit 20           # 沪金最近20条1小时K线"
    echo "  $0 kline -s 000001.SZ --start 2026-06-01 # 平安银行6月K线"
    echo "  $0 kline maotai -n 5 --format json       # 贵州茅台JSON输出"
    echo "  $0 kline rb -n 5 --fields close,volume   # 指定输出字段"
    echo "  $0 kline -s IF00.CFFEX -f 15m --tail 10  # 股指15分钟线尾10条"
    echo "  $0 kline --symbols 000001.SZ,600000.SH -n 5  # 批量查询多品种"
}

# ==================== 实时行情查询 ====================

cmd_quote() {
    check_python || exit 1

    local symbols=""
    local format="table"

    # 预设快捷方式
    case "${1:-}" in
        metals)
            symbols="AU00.SHFE,AG00.SHFE" ; shift ;;
        blacks)
            symbols="rb00.SHFE,i00.DCE,j00.DCE" ; shift ;;
        oils)
            symbols="sc00.INE,TA00.CZCE,MA00.CZCE" ; shift ;;
        index_futures)
            symbols="IF00.CFFEX,IC00.CFFEX,IH00.CFFEX,IM00.CFFEX" ; shift ;;
        etfs)
            symbols="510050.SH,510300.SH,510500.SH" ; shift ;;
        -h|--help)
            show_quote_help
            return 0 ;;
    esac

    # 解析参数
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -s|--symbols)
                symbols="$2"; shift 2 ;;
            --format)
                format="$2"; shift 2 ;;
            -h|--help)
                show_quote_help
                return 0 ;;
            *)
                if [ -z "$symbols" ] && [[ ! "$1" =~ ^- ]]; then
                    symbols="$1"
                else
                    warn "未知参数: $1"
                fi
                shift ;;
        esac
    done

    if [ -z "$symbols" ]; then
        error "请指定品种代码"
        echo ""
        show_quote_help
        return 1
    fi

    _run_cli "quote" "-s" "$symbols" "--format" "$format"
}

show_quote_help() {
    echo "用法: $0 quote <品种|预设> [选项]"
    echo ""
    echo "快捷预设:"
    echo "  metals          贵金属组合 (AU+AG)"
    echo "  blacks          黑色系组合 (RB+I+J)"
    echo "  oils            能化组合 (SC+TA+MA)"
    echo "  index_futures   股指期货组合 (IF+IC+IH+IM)"
    echo "  etfs            ETF组合 (上证50+沪深300+中证500)"
    echo ""
    echo "选项:"
    echo "  -s, --symbols S1,S2,...  品种代码（逗号分隔）"
    echo "  --format FORMAT          输出格式: table/json"
    echo ""
    echo "示例:"
    echo "  $0 quote metals                         # 贵金属行情"
    echo "  $0 quote blacks --format json           # 黑色系JSON"
    echo "  $0 quote -s AU00.SHFE,rb00.SHFE,IF00.CFFEX  # 多品种"
}

# ==================== 分时图查询 ====================

cmd_intraday() {
    check_python || exit 1

    local symbol=""
    local period="1"
    local format="table"
    local limit=""

    # 解析参数
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -s|--symbol)
                symbol="$2"; shift 2 ;;
            -p|--period)
                period="$2"; shift 2 ;;
            --format)
                format="$2"; shift 2 ;;
            -n|--limit)
                limit="$2"; shift 2 ;;
            -h|--help)
                show_intraday_help
                return 0 ;;
            *)
                if [ -z "$symbol" ] && [[ ! "$1" =~ ^- ]]; then
                    symbol="$1"
                else
                    warn "未知参数: $1"
                fi
                shift ;;
        esac
    done

    if [ -z "$symbol" ]; then
        error "请指定品种代码"
        echo ""
        show_intraday_help
        return 1
    fi

    # 智能补全交易所后缀
    if [[ ! "$symbol" =~ \. ]]; then
        symbol=$(_guess_exchange "$symbol")
    fi

    local cmd_args=("intraday" "-s" "$symbol" "-p" "$period")
    [ -n "$format" ] && cmd_args+=("--format" "$format")
    [ -n "$limit" ]  && cmd_args+=("-n" "$limit")

    _run_cli "${cmd_args[@]}"
}

show_intraday_help() {
    echo "用法: $0 intraday <品种代码> [选项]"
    echo ""
    echo "分时图数据查询，通过 akshare stock_zh_a_minute 接口获取。"
    echo "支持股票/ETF 品种，期货暂不支持。"
    echo ""
    echo "选项:"
    echo "  -s, --symbol CODE   品种代码"
    echo "  -p, --period MIN    分时周期（分钟），默认1"
    echo "  -n, --limit N       显示最近N条"
    echo "  --format FORMAT     输出格式: table/json"
    echo ""
    echo "示例:"
    echo "  $0 intraday 000001.SZ               # 平安银行1分钟分时图"
    echo "  $0 intraday 000001.SZ -p 5          # 平安银行5分钟分时图"
    echo "  $0 intraday 600519.SH --format json # 贵州茅台JSON输出"
}

# ==================== 策略回测 ====================

cmd_backtest() {
    check_python || exit 1

    local strategy=""
    local symbol=""
    local start_date=""
    local end_date=""
    local frequency="1d"
    local capital=""
    local params=""
    local format="table"
    local do_list=false
    local do_compare=false
    local do_signals=false

    # 如果没有参数，显示帮助
    if [ $# -eq 0 ]; then
        show_backtest_help
        return 0
    fi

    # 解析参数
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --strategy)
                strategy="$2"; shift 2 ;;
            -s|--symbol)
                symbol="$2"; shift 2 ;;
            --start)
                start_date="$2"; shift 2 ;;
            --end)
                end_date="$2"; shift 2 ;;
            -f|--frequency)
                frequency="$2"; shift 2 ;;
            -c|--capital)
                capital="$2"; shift 2 ;;
            --params)
                params="$2"; shift 2 ;;
            --format)
                format="$2"; shift 2 ;;
            --list)
                do_list=true; shift ;;
            --compare)
                do_compare=true; shift ;;
            --signals)
                do_signals=true; shift ;;
            -h|--help)
                show_backtest_help
                return 0 ;;
            *)
                warn "未知参数: $1"
                shift ;;
        esac
    done

    # --list 不需要其他参数
    if [ "$do_list" = true ]; then
        _run_cli "backtest" "--list"
        return $?
    fi

    # --compare 只需要 symbol
    if [ "$do_compare" = true ]; then
        if [ -z "$symbol" ]; then
            error "策略对比需要指定 --symbol 品种代码"
            return 1
        fi
        local cmd_args=("backtest" "--compare" "-s" "$symbol")
        [ -n "$start_date" ]  && cmd_args+=("--start" "$start_date")
        [ -n "$end_date" ]    && cmd_args+=("--end" "$end_date")
        [ -n "$frequency" ]   && cmd_args+=("-f" "$frequency")
        [ -n "$capital" ]     && cmd_args+=("-c" "$capital")
        [ -n "$format" ]      && cmd_args+=("--format" "$format")
        [ "$do_signals" = true ] && cmd_args+=("--signals")
        _run_cli "${cmd_args[@]}"
        return $?
    fi

    # 单策略回测
    if [ -z "$strategy" ]; then
        error "请指定 --strategy 策略ID"
        echo ""
        echo "提示: 使用 '$0 backtest --list' 查看可用策略"
        return 1
    fi
    if [ -z "$symbol" ]; then
        error "请指定 --symbol 品种代码"
        return 1
    fi

    local cmd_args=("backtest" "--strategy" "$strategy" "-s" "$symbol")
    [ -n "$start_date" ]  && cmd_args+=("--start" "$start_date")
    [ -n "$end_date" ]    && cmd_args+=("--end" "$end_date")
    [ -n "$frequency" ]   && cmd_args+=("-f" "$frequency")
    [ -n "$capital" ]     && cmd_args+=("-c" "$capital")
    [ -n "$params" ]      && cmd_args+=("--params" "$params")
    [ -n "$format" ]      && cmd_args+=("--format" "$format")
    [ "$do_signals" = true ] && cmd_args+=("--signals")

    _run_cli "${cmd_args[@]}"
}

show_backtest_help() {
    echo "用法: $0 backtest [选项]"
    echo ""
    echo "子命令:"
    echo "  --list                        列出所有可用内置策略"
    echo "  --compare                     对比所有内置策略的表现（需 --symbol）"
    echo "  --strategy ID                 指定策略ID 运行单策略回测（需 --symbol）"
    echo ""
    echo "选项:"
    echo "  --strategy ID       策略ID，如 s01_trend_follow 或简写 s01"
    echo "  -s, --symbol CODE   品种代码"
    echo "  --start DATE        回测开始日期"
    echo "  --end DATE          回测结束日期"
    echo "  -f, --frequency FREQ  K线周期: 1d(日) 1h(时) 1m/5m/15m/30m(分)"
    echo "  -c, --capital AMT   初始资金（默认 100000）"
    echo "  --params JSON       策略参数JSON，如 '{\"fast_ma\":10,\"slow_ma\":30}'"
    echo "  --format FORMAT     输出格式: table/json"
    echo "  --signals           显示详细交易信号列表"
    echo "  --compare           对比所有策略在同一品种上的表现"
    echo ""
    echo "示例:"
    echo "  $0 backtest --list                              # 列出所有策略"
    echo "  $0 backtest --strategy s01 -s rb00.SHFE \\"
    echo "            --start 2026-01-01 -c 500000            # 单策略回测"
    echo "  $0 backtest --strategy s01 -s rb00.SHFE \\"
    echo "            --start 2026-06-01 --signals            # 显示交易信号"
    echo "  $0 backtest --compare -s rb00.SHFE \\"
    echo "            --start 2026-06-01                      # 策略对比"
    echo "  $0 backtest --strategy s03 -s 000001.SZ \\"
    echo "            --start 2026-01-01 --params '{\"rsi_period\":7}'"
    echo "  $0 backtest --compare -s IF00.CFFEX \\"
    echo "            --start 2026-06-01 --format json        # JSON格式对比"
}

# ==================== 便捷快捷方式 ====================

# 快速查看主流品种行情（一键查看多个预设组合）
cmd_quick() {
    case "${1:-}" in
        futures)
            header "期货主力行情"
            cmd_quote "AU00.SHFE,AG00.SHFE,rb00.SHFE,i00.DCE,j00.DCE,sc00.INE,MA00.CZCE,TA00.CZCE,IF00.CFFEX" ;;
        stocks)
            header "股票行情"
            cmd_quote "000001.SZ,600519.SH,000858.SZ,600036.SH,601318.SH" ;;
        etfs)
            header "ETF行情"
            cmd_quote "510050.SH,510300.SH,510500.SH,159915.SZ" ;;
        *)
            echo "用法: $0 quick {futures|stocks|etfs}"
            echo ""
            echo "  futures   主流期货主力合约行情"
            echo "  stocks    核心股票行情"
            echo "  etfs      主要ETF行情"
            return 1 ;;
    esac
}

# ==================== 数据下载更新 ====================

cmd_data() {
    check_python || exit 1

    local task="${1:-all}"
    shift

    # 交易所快捷命令：dce/czce/shfe/ine/cffex/gfex → future_kline --exchange
    case "$task" in
        dce|czce|shfe|ine|cffex|gfex)
            _run_cli "data" "--task" "future_kline" "--exchange" "$task" "$@"
            ;;
        all|check|morning|evening|future_kline|equity|main_future|stock_kline|zs_kline|today_stock|today_zs|convert)
            _run_cli "data" "--task" "$task" "$@"
            ;;
        -h|--help)
            show_data_help
            ;;
        *)
            warn "未知任务: $task"
            echo ""
            show_data_help
            return 1
            ;;
    esac
}

show_data_help() {
    echo "用法: $0 data [任务类型] [选项]"
    echo ""
    echo "对 DataUpdater 定时任务提供手工执行一次的能力"
    echo ""
    echo "可用任务:"
    echo "  all             全量更新（默认）"
    echo "  check           检查本地数据状态"
    echo "  morning         早间更新（除权除息+股票/指数历史K线）"
    echo "  evening         晚间更新（期货/股票当日K线+转换+主力合约）"
    echo "  future_kline    期货日线下载（全部期货交易所）"
    echo "  equity          除权除息更新"
    echo "  main_future     主力合约更新"
    echo "  stock_kline     股票历史K线"
    echo "  zs_kline        指数历史K线"
    echo "  today_stock     今日股票K线"
    echo "  today_zs        今日指数K线"
    echo "  convert         转换K线数据"
    echo ""
    echo "交易所快捷命令（仅下载+转换指定交易所）:"
    echo "  dce             大商所"
    echo "  czce            郑商所"
    echo "  shfe            上期所"
    echo "  ine             上海国际能源交易中心"
    echo "  cffex           中金所"
    echo "  gfex            广期所"
    echo ""
    echo "任务专属选项:"
    echo "  stock_kline:"
    echo "    --market, -m   指定交易所: sse(上交所) szse(深交所) bse(北交所)"
    echo "                   根据代码前缀判断，不指定则处理全部"
    echo "    --type         指定品种: stock(股票) fund(基金)"
    echo "                   根据代码前缀判断，不指定则全部下载"
    echo "  equity:"
    echo "    --prefix, -p   只更新指定前缀的证券代码（如 600、000、30）"
    echo "                   支持逗号分隔多个前缀（如 600,000,30）"
    echo "  future_kline / convert:"
    echo "    --exchange, -e 指定交易所（需用 --task 形式，快捷命令自动指定）"
    echo ""
    echo "示例:"
    echo "  $0 data                                    # 全量更新"
    echo "  $0 data check                              # 检查数据状态"
    echo "  $0 data morning                            # 早间更新"
    echo "  $0 data evening                            # 晚间更新"
    echo "  $0 data future_kline                       # 下载所有期货日线"
    echo "  $0 data dce                                # 仅下载大商所"
    echo "  $0 data czce                               # 仅下载郑商所"
    echo "  $0 data equity                             # 仅更新除权除息"
    echo "  $0 data equity --prefix 600                # 仅更新600开头的除权除息"
    echo "  $0 data equity --prefix 600,000            # 仅更新指定前缀"
    echo "  $0 data stock_kline --market sse           # 仅下载上交所股票/基金"
    echo "  $0 data stock_kline --type fund            # 仅下载基金"
    echo "  $0 data stock_kline --market szse --type stock  # 仅深交所股票"
}

# 查看近期K线（默认策略：最近10条日K线）
cmd_recent() {
    local symbol="${1:-}"
    local n="${2:-10}"
    local freq="${3:-1d}"

    if [ -z "$symbol" ]; then
        echo "用法: $0 recent <品种代码|预设> [条数] [周期]"
        echo ""
        echo "示例:"
        echo "  $0 recent rb 20         # 螺纹钢最近20条日线"
        echo "  $0 recent au 5 1h       # 沪金最近5条1小时线"
        return 1
    fi

    cmd_kline "$symbol" -f "$freq" -n "$n"
}

# ==================== 帮助信息 ====================

show_main_help() {
    echo ""
    echo -e "${BOLD}AgiQuant CLI 工具 v${APP_VERSION}${NC}"
    echo ""
    echo "用法: $0 <命令> [选项]"
    echo ""
    echo -e "${CYAN}可用命令:${NC}"
    echo "  kline         K线历史数据查询（日/周/月/季/年/分钟/小时，支持批量代码）"
    echo "  intraday      日内分时图数据查询（akshare 分钟级 OHLCV，股票/ETF）"
    echo "  quote         实时行情查询（tqsdk / akshare / 新浪财经）"
    echo "  backtest      内置策略回测分析"
    echo "  data          本地数据下载与更新（手工执行定时任务）"
    echo "  recent        快速查看近期K线（便捷命令）"
    echo "  quick         一键查看主流品种行情（便捷命令）"
    echo ""
    echo -e "${CYAN}K线频率支持:${NC}"
    echo "  日线以上: 1d(日) 1w(周) 1M(月) 3M(季) 1Y(年)"
    echo "  日内:    1m 5m 15m 30m 1h 4h 8h 12h"
    echo ""
    echo -e "${CYAN}快速上手:${NC}"
    echo "  # K线查询"
    echo "  $0 kline rb -n 10                                # 螺纹钢日线"
    echo "  $0 kline --symbols 000001.SZ,600000.SH -n 5      # 批量股票K线"
    echo "  $0 kline au00 -f 1h --limit 20                   # 沪金1小时线"
    echo "  $0 kline IF00.CFFEX -f 15m --tail 10             # 股指15分钟线"
    echo "  $0 kline maotai -n 5 --format json               # JSON输出"
    echo ""
    echo "  # 分时图"
    echo "  $0 intraday 000001.SZ                             # 平安银行1分钟分时"
    echo "  $0 intraday 000001.SZ -p 5 -n 10                 # 5分钟分时图"
    echo ""
    echo "  # 实时行情"
    echo "  $0 quote metals                                   # 贵金属行情"
    echo "  $0 quote hs300                                    # 沪深300成分股"
    echo ""
    echo "  # 回测分析"
    echo "  $0 backtest --list                                # 查看内置策略"
    echo "  $0 backtest --strategy s01 -s rb00.SHFE --start 2026-06-01"
    echo ""
    echo "  # 数据管理"
    echo "  $0 data                                            # 全量更新"
    echo "  $0 data morning                                    # 早间更新"
    echo "  $0 data evening                                    # 晚间更新"
    echo ""
    echo "  # 便捷命令"
    echo "  $0 recent au 20                                   # 沪金最近20条"
    echo "  $0 quick futures                                  # 期货行情一览"
    echo ""
    echo -e "${CYAN}数据路由:${NC}"
    echo "  日/周/月/季/年 → 本地 CSV                   （快速，离线可用）"
    echo "  分钟/小时(期货) → tqsdk → akshare 逐级回退"
    echo "  分钟/小时(股票) → akshare"
    echo "  分时图          → akshare stock_zh_a_minute"
    echo ""
    echo "使用 '$0 <命令> --help' 查看各命令详细帮助"
    echo ""
}

# ==================== 主入口 ====================

case "${1:-}" in
    # ---- K线数据 ----
    kline)
        shift
        cmd_kline "$@"
        ;;

    # ---- 数据管理 ----
    data)
        shift
        cmd_data "$@"
        ;;

    # ---- 实时行情 ----
    quote)
        shift
        cmd_quote "$@"
        ;;

    # ---- 分时图 ----
    intraday)
        shift
        cmd_intraday "$@"
        ;;

    # ---- 策略回测 ----
    backtest|bt)
        shift
        cmd_backtest "$@"
        ;;

    # ---- 快捷命令 ----
    recent)
        shift
        cmd_recent "$@"
        ;;
    quick)
        shift
        cmd_quick "$@"
        ;;

    # ---- 版本 ----
    version|-v|--version)
        echo "AgiQuant CLI v${APP_VERSION}"
        ;;

    # ---- 环境检查 ----
    check|env)
        echo ""
        echo -e "${BOLD}CLI 环境检查${NC}"
        echo ""
        if check_python; then
            success "Python: $(python3 --version)"
        fi
        if _check_import &>/dev/null; then
            success "CLI 模块导入正常"
        else
            warn "CLI 模块导入失败，请检查项目依赖"
        fi
        echo ""
        ;;

    # ---- 帮助 ----
    help|-h|--help|"")
        show_main_help
        ;;

    *)
        # 尝试直接透传给 kline（如 ./agiquant-cli.sh rb00.SHFE -n 10）
        if [[ "$1" =~ \. ]]; then
            _symbol="$1"
            shift
            cmd_kline -s "$_symbol" "$@"
        else
            warn "未知命令: $1"
            echo ""
            show_main_help
            exit 1
        fi
        ;;
esac
