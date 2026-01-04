#!/bin/bash

# Boss直聘自动化检索 Agent - Conda 环境自动安装脚本
# 默认环境名: webtools

ENV_NAME="webtools"
PYTHON_VERSION="3.10"

echo "🚀 Boss直聘自动化检索 Agent - Conda 环境安装"
echo "=============================================="
echo ""

# 检查 conda 是否安装
if ! command -v conda &> /dev/null; then
    echo "❌ 未找到 conda，请先安装 Anaconda 或 Miniconda"
    echo "下载地址: https://www.anaconda.com/download 或 https://docs.conda.io/en/latest/miniconda.html"
    exit 1
fi

echo "✅ 检测到 conda: $(conda --version)"
echo ""

# 检查环境是否已存在
if conda env list | grep -q "^${ENV_NAME} "; then
    echo "⚠️  环境 '${ENV_NAME}' 已存在"
    read -p "是否删除并重新创建？(y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "🗑️  删除现有环境..."
        conda env remove -n "${ENV_NAME}" -y
    else
        echo "📦 使用现有环境..."
        echo ""
        echo "激活环境命令:"
        echo "  conda activate ${ENV_NAME}"
        echo ""
        echo "或者运行:"
        echo "  source activate_conda.sh"
        exit 0
    fi
fi

# 创建 conda 环境
echo "📦 创建 conda 环境: ${ENV_NAME} (Python ${PYTHON_VERSION})..."
conda create -n "${ENV_NAME}" python="${PYTHON_VERSION}" -y

if [ $? -ne 0 ]; then
    echo "❌ 创建 conda 环境失败"
    exit 1
fi

echo "✅ 环境创建成功"
echo ""

# 激活环境并安装依赖
echo "📥 激活环境并安装依赖..."

# 使用 conda run 在环境中执行命令
conda run -n "${ENV_NAME}" pip install --upgrade pip

echo "📦 安装项目依赖..."
conda run -n "${ENV_NAME}" pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ 安装依赖失败"
    exit 1
fi

echo "✅ 依赖安装成功"
echo ""

# 安装 Playwright 浏览器
echo "🌐 安装 Playwright 浏览器..."
conda run -n "${ENV_NAME}" playwright install chromium

if [ $? -ne 0 ]; then
    echo "⚠️  Playwright 浏览器安装失败，但可以稍后手动安装"
    echo "   运行: conda run -n ${ENV_NAME} playwright install chromium"
else
    echo "✅ Playwright 浏览器安装成功"
fi

echo ""
echo "=============================================="
echo "✅ 安装完成！"
echo ""
echo "📋 使用方法："
echo ""
echo "1. 激活环境："
echo "   conda activate ${ENV_NAME}"
echo ""
echo "2. 配置环境变量："
echo "   cp env.example .env"
echo "   # 编辑 .env 文件，填入您的配置"
echo ""
echo "3. 运行程序："
echo "   python main.py -q \"找北京的Python开发工程师岗位\""
echo ""
echo "或者使用快速启动脚本："
echo "   ./run_conda.sh"
echo ""
echo "=============================================="

