#!/bin/bash

# AgiQuant API 测试脚本

BASE_URL="http://localhost:8000"

echo "======================================"
echo "  AgiQuant API 功能测试"
echo "======================================"
echo ""

# 1. 健康检查
echo "1️⃣  测试健康检查..."
curl -s $BASE_URL/health | python3 -m json.tool
echo ""

# 2. 投资组合摘要
echo "2️⃣  测试投资组合摘要..."
curl -s $BASE_URL/api/v1/v1/portfolio/summary | python3 -m json.tool
echo ""

# 3. 策略列表
echo "3️⃣  测试策略列表..."
curl -s $BASE_URL/api/v1/v1/strategy/list | python3 -m json.tool
echo ""

# 4. 账户信息
echo "4️⃣  测试账户管理..."
curl -s $BASE_URL/api/v1/v1/accounts | python3 -m json.tool 2>&1 | head -20
echo ""

# 5. 回测列表
echo "5️⃣  测试回测列表..."
curl -s $BASE_URL/api/v1/v1/backtest | python3 -m json.tool 2>&1 | head -20
echo ""

# 6. 配置管理
echo "6️⃣  测试配置管理..."
curl -s $BASE_URL/api/v1/v1/config/sources | python3 -m json.tool 2>&1 | head -20
echo ""

echo "======================================"
echo "  测试完成！"
echo "======================================"
echo ""
echo "📊 访问前端: http://localhost:3000"
echo "📚 API文档: $BASE_URL/docs"
echo ""
