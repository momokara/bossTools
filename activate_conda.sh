#!/bin/bash

# Boss直聘自动化检索 Agent - Conda 环境激活脚本

ENV_NAME="webtools"

# 检查 conda 是否安装
if ! command -v conda &> /dev/null; then
    echo "❌ 未找到 conda，请先安装 Anaconda 或 Miniconda"
    exit 1
fi

# 检查环境是否存在
if ! conda env list | grep -q "^${ENV_NAME} "; then
    echo "❌ 环境 '${ENV_NAME}' 不存在"
    echo "请先运行安装脚本:"
    echo "   ./setup_conda.sh"
    exit 1
fi

# 初始化 conda
eval "$(conda shell.bash hook)"

# 激活环境
echo "🔄 激活 conda 环境: ${ENV_NAME}..."
conda activate "${ENV_NAME}"

if [ $? -eq 0 ]; then
    echo "✅ 环境激活成功！"
    echo ""
    echo "当前环境: ${CONDA_DEFAULT_ENV}"
    echo "Python 版本: $(python --version)"
    echo ""
    echo "您现在可以运行:"
    echo "  python main.py -q \"找北京的Python开发工程师岗位\""
    echo ""
    echo "退出环境: conda deactivate"
else
    echo "❌ 环境激活失败"
    exit 1
fi

