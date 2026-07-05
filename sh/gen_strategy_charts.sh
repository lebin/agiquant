#!/bin/bash
# 批量生成所有V9.5策略的净值曲线图

set -e

OUTPUT_DIR="data/reports/strategy_charts"
mkdir -p "$OUTPUT_DIR"

echo "=========================================="
echo "  批量生成V9.5策略净值曲线图"
echo "=========================================="
echo ""

# 所有V9.5策略ID
STRATEGIES=(
    "s_v95_long_rule1_support"
    "s_v95_long_rule2_trend"
    "s_v95_long_rule3_safest"
    "s_v95_long_rule6_breakout"
    "s_v95_long_rule7_fifty"
    "s_v95_long_rule8_double"
    "s_v95_long_rule9_exhaustion"
    "s_v95_short_rule10_limit_up"
    "s_v95_short_rule1_resistance"
    "s_v95_short_rule2_trend"
    "s_v95_short_rule6_breakdown"
    "s_v95_market_strength"
    "s_v95_volume_confirm"
)

# 测试品种
SYMBOL="rb2501"
START_DATE="2025-01-01"
END_DATE="2025-12-31"

TOTAL=${#STRATEGIES[@]}
COUNT=0

for STRATEGY in "${STRATEGIES[@]}"; do
    COUNT=$((COUNT + 1))
    OUTPUT_FILE="$OUTPUT_DIR/${STRATEGY}_equity.png"

    echo "[$COUNT/$TOTAL] 生成: $STRATEGY"

    # 执行回测并保存结果
    RESULT=$(python -m src.cli backtest \
        --strategy "$STRATEGY" \
        --symbol "$SYMBOL" \
        --start "$START_DATE" \
        --end "$END_DATE" \
        --format json 2>/dev/null)

    # 提取task_id
    TASK_ID=$(echo "$RESULT" | python -c "import sys, json; print(json.load(sys.stdin).get('task_id', ''))" 2>/dev/null)

    if [ -n "$TASK_ID" ]; then
        # 生成净值曲线图
        python -m src.cli backtest --chart "$TASK_ID" -o "$OUTPUT_FILE" 2>/dev/null
        echo "    -> $OUTPUT_FILE"
    else
        echo "    -> 跳过（无回测结果）"
    fi
done

echo ""
echo "=========================================="
echo "  完成！共生成 $TOTAL 个策略的净值曲线图"
echo "  输出目录: $OUTPUT_DIR"
echo "=========================================="
