#!/bin/bash

# Boss直聘自动化检索 Agent 启动脚本

echo "🚀 启动 Boss直聘自动化检索 Agent..."
echo ""

# 检查 .env 文件是否存在
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，正在从 env.example 创建..."
    cp env.example .env
    echo "✅ 已创建 .env 文件，请编辑后填入您的配置"
    echo ""
fi

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 Python3，请先安装 Python 3.8+"
    exit 1
fi

# 检查依赖是否安装
if ! python3 -c "import playwright" 2>/dev/null; then
    echo "📦 正在安装依赖..."
    pip install -r requirements.txt
    echo "📦 正在安装 Playwright 浏览器..."
    playwright install chromium
fi

# 运行主程序
python3 main.py "$@"

