# 故障排除指南

## 常见问题

### 1. Conda 环境运行时提示 "Aborted!"

**问题**：使用 `./run_conda.sh` 时遇到 "Aborted!" 错误

**原因**：旧版本的脚本使用 `conda run`，无法处理交互式输入

**解决方案**：
- 使用更新后的脚本（已修复）
- 或者直接传递参数，避免交互式提示：
  ```bash
  ./run_conda.sh -q "找北京的Python开发工程师岗位"
  ```

### 2. 环境激活失败

**问题**：`conda activate` 命令不工作

**解决方案**：
```bash
# 初始化 conda
eval "$(conda shell.bash hook)"

# 然后激活环境
conda activate webtools
```

或者直接使用：
```bash
source activate_conda.sh
```

### 3. 缺少依赖包

**问题**：导入错误，提示缺少模块

**解决方案**：
```bash
# 激活环境
conda activate webtools

# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium
```

### 4. Stagehand 导入错误

**问题**：`ModuleNotFoundError: No module named 'stagehand'`

**解决方案**：
```bash
# 确保已激活 conda 环境
conda activate webtools

# 安装 stagehand
pip install stagehand

# 验证安装
python -c "import stagehand; print('Stagehand 安装成功')"
```

### 5. API Key 未配置

**问题**：提示需要 MODEL_API_KEY 或 OPENAI_API_KEY

**解决方案**：
1. 复制环境变量模板：
   ```bash
   cp env.example .env
   ```

2. 编辑 `.env` 文件，添加：
   ```env
   MODEL_API_KEY=your_api_key
   # 或者
   OPENAI_API_KEY=your_openai_api_key
   ```

### 6. 浏览器启动失败

**问题**：Playwright 无法启动浏览器

**解决方案**：
```bash
# 重新安装浏览器
playwright install chromium

# 或者安装所有浏览器
playwright install
```

### 7. 登录验证码问题

**问题**：遇到验证码无法自动处理

**解决方案**：
- 程序会暂停并等待您手动处理验证码（120秒）
- 在新打开的浏览器窗口中完成验证
- 如果超时，可以重新运行程序

### 8. 网络连接问题

**问题**：API 调用失败

**解决方案**：
1. 检查网络连接
2. 检查防火墙设置
3. 验证 API Key 是否正确
4. 查看日志文件了解详细错误

## 调试技巧

### 查看日志

```bash
# 查看最新的日志
tail -f logs/app_$(date +%Y-%m-%d).log

# 查看今天的日志
cat logs/app_$(date +%Y-%m-%d).log
```

### 启用详细输出

在运行脚本时添加环境变量：
```bash
export LOG_LEVEL=DEBUG
python main.py -q "搜索查询"
```

### 测试 Stagehand 安装

```bash
# 激活环境
conda activate webtools

# 测试导入
python -c "from stagehand import Stagehand; print('Stagehand 导入成功')"
```

### 检查环境变量

```bash
# 查看所有环境变量
conda activate webtools
env | grep -E "(MODEL|OPENAI|SIJI|BOSS)"
```

## 获取帮助

如果以上方法都无法解决问题：

1. 检查项目 README.md
2. 查看 STAGEHAND_INTEGRATION.md
3. 查看日志文件中的详细错误信息
4. 确保所有依赖都已正确安装

