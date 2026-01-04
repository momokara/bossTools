#!/bin/bash

# Boss直聘自动化检索 Agent - Conda 环境快速启动脚本

ENV_NAME="webtools"

echo "🚀 启动 Boss直聘自动化检索 Agent (Conda 环境: ${ENV_NAME})..."
echo ""

# 检查 conda 是否安装
if ! command -v conda &> /dev/null; then
    echo "❌ 未找到 conda，请先运行安装脚本:"
    echo "   ./setup_conda.sh"
    exit 1
fi

# 检查环境是否存在
if ! conda env list | grep -q "^${ENV_NAME} "; then
    echo "❌ 环境 '${ENV_NAME}' 不存在"
    echo "请先运行安装脚本:"
    echo "   ./setup_conda.sh"
    exit 1
fi

# 检查 .env 文件是否存在
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，正在从 env.example 创建..."
    cp env.example .env
    echo "✅ 已创建 .env 文件，请编辑后填入您的配置"
    echo ""
fi

# 初始化 conda（如果尚未初始化）
if ! type conda | grep -q function; then
    eval "$(conda shell.bash hook)"
fi

# 激活环境并运行程序（这样可以处理交互式输入）
echo "🔧 激活 conda 环境 '${ENV_NAME}' 并运行..."
echo ""

# 保存当前环境
ORIGINAL_CONDA_ENV="${CONDA_DEFAULT_ENV:-}"

# 激活目标环境并运行程序
conda activate "${ENV_NAME}"

# 检查激活是否成功
if [ "$?" -ne 0 ]; then
    echo "❌ 激活环境失败"
    exit 1
fi

# 运行主程序
python main.py "$@"

# 保存退出码
EXIT_CODE=$?

# 如果之前有激活的环境，尝试恢复
if [ -n "$ORIGINAL_CONDA_ENV" ]; then
    conda activate "$ORIGINAL_CONDA_ENV" 2>/dev/null
fi

# 退出并返回程序的退出码
exit $EXIT_CODE

