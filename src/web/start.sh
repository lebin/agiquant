#!/bin/bash

# AgiQuant Web 启动脚本

echo "======================================"
echo "  AgiQuant Web - 量化交易管理后台"
echo "======================================"
echo ""

# 检查Node.js版本
if ! command -v node &> /dev/null; then
    echo "错误: 未找到 Node.js，请先安装 Node.js >= 16.0.0"
    exit 1
fi

echo "Node.js 版本: $(node -v)"
echo "npm 版本: $(npm -v)"
echo ""

# 检查依赖
if [ ! -d "node_modules" ]; then
    echo "正在安装依赖..."
    npm install --registry=https://registry.npmmirror.com
fi

# 启动开发服务器
echo "启动开发服务器..."
echo "访问地址: http://localhost:3000"
echo ""
npm run dev
