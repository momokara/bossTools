# Conda 环境安装指南

本项目提供了自动化的 Conda 环境安装脚本，默认环境名为 `webtools`。

## 📦 自动安装

### 一键安装

```bash
./setup_conda.sh
```

这个脚本会自动：
- ✅ 检查 conda 是否安装
- ✅ 创建名为 `webtools` 的 conda 环境（Python 3.10）
- ✅ 安装所有项目依赖
- ✅ 安装 Playwright 浏览器

### 安装步骤说明

1. **检查环境**
   - 如果环境已存在，会询问是否重新创建

2. **创建环境**
   - 使用 Python 3.10 创建新环境

3. **安装依赖**
   - 自动从 `requirements.txt` 安装所有包

4. **安装浏览器**
   - 自动安装 Playwright Chromium 浏览器

## 🚀 使用 Conda 环境

### 方式一：使用快速启动脚本（推荐）

```bash
./run_conda.sh -q "找北京的Python开发工程师岗位"
```

这个脚本会自动：
- 检查环境是否存在
- 检查 `.env` 文件
- 在 conda 环境中运行程序

### 方式二：手动激活环境

```bash
# 激活环境
./activate_conda.sh

# 或者使用 conda 命令
conda activate webtools

# 运行程序
python main.py -q "找北京的Python开发工程师岗位"
```

### 方式三：使用 conda run（无需激活）

```bash
conda run -n webtools python main.py -q "找北京的Python开发工程师岗位"
```

## 📋 脚本说明

### setup_conda.sh
**功能**: 自动安装和配置 conda 环境

**用法**:
```bash
./setup_conda.sh
```

**特点**:
- 自动检测 conda 是否安装
- 智能处理已存在的环境
- 自动安装所有依赖
- 友好的错误提示

### run_conda.sh
**功能**: 在 conda 环境中快速运行程序

**用法**:
```bash
./run_conda.sh [程序参数]
```

**示例**:
```bash
./run_conda.sh -q "找Python岗位" -t job
./run_conda.sh -q "搜索简历" -t resume -m 20
```

**特点**:
- 自动检查环境
- 自动检查配置文件
- 支持所有命令行参数

### activate_conda.sh
**功能**: 激活 conda 环境的辅助脚本

**用法**:
```bash
source activate_conda.sh
# 或者
./activate_conda.sh
```

**特点**:
- 自动初始化 conda
- 激活指定环境
- 显示环境信息

## 🔧 手动管理环境

如果需要手动管理 conda 环境：

### 创建环境
```bash
conda create -n webtools python=3.10 -y
```

### 激活环境
```bash
conda activate webtools
```

### 安装依赖
```bash
pip install -r requirements.txt
playwright install chromium
```

### 删除环境
```bash
conda env remove -n webtools
```

### 查看环境列表
```bash
conda env list
```

## ❓ 常见问题

### Q: 如果 conda 未安装怎么办？

A: 请先安装 Anaconda 或 Miniconda：
- Anaconda: https://www.anaconda.com/download
- Miniconda: https://docs.conda.io/en/latest/miniconda.html

### Q: 可以更改环境名称吗？

A: 可以，编辑 `setup_conda.sh` 文件，修改 `ENV_NAME` 变量：
```bash
ENV_NAME="your_env_name"
```

### Q: 安装失败怎么办？

A: 
1. 检查网络连接
2. 检查 conda 是否正确安装
3. 查看错误信息，手动执行失败的步骤

### Q: 如何更新依赖？

A: 
```bash
conda activate webtools
pip install -r requirements.txt --upgrade
```

### Q: 如何查看已安装的包？

A:
```bash
conda activate webtools
pip list
```

## 💡 优势

使用 Conda 环境的优势：
- ✅ 隔离的 Python 环境，避免依赖冲突
- ✅ 易于管理和重现
- ✅ 支持多版本 Python
- ✅ 方便团队协作

## 📝 注意事项

1. 首次运行 `setup_conda.sh` 可能需要几分钟时间
2. 确保有足够的磁盘空间（约 1-2 GB）
3. 如果遇到权限问题，可能需要使用 `sudo`（不推荐）
4. 建议定期更新依赖包

