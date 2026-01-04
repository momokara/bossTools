# 使用官方 Stagehand Python SDK

本项目现已切换到使用官方 Stagehand Python SDK 进行浏览器自动化。

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

或者使用 Conda：

```bash
./setup_conda.sh
```

### 2. 配置环境变量

编辑 `.env` 文件，添加以下配置：

```env
# Stagehand 模型 API Key（必需）
# 支持 OpenAI, Anthropic 等模型提供商
MODEL_API_KEY=your_model_api_key
# 或者使用 OPENAI_API_KEY
OPENAI_API_KEY=your_openai_api_key

# 硅基流动 API 配置（用于自然语言理解和数据提取）
SIJI_API_KEY=your_siji_api_key
SIJI_API_URL=https://api.sijilow.com/v1
SIJI_MODEL=deepseek-ai/DeepSeek-V3.2

# Boss直聘登录凭据
BOSS_USERNAME=your_username
BOSS_PASSWORD=your_password

# 可选：Browserbase 配置（用于云端浏览器）
# BROWSERBASE_API_KEY=your_browserbase_api_key
# BROWSERBASE_PROJECT_ID=your_browserbase_project_id
```

### 3. 运行程序

```bash
python main.py -q "找北京的Python开发工程师岗位"
```

## 📋 主要变更

### 浏览器自动化

- ✅ 使用官方 `stagehand` Python 包
- ✅ 支持 `LOCAL` 模式（本地浏览器）
- ✅ 支持 `BROWSERBASE` 模式（云端浏览器）

### API 方法

所有浏览器操作都通过 Stagehand 的标准 API：

```python
# 执行操作
await browser.act("点击登录按钮")

# 提取数据
result = await browser.extract(
    "提取页面标题",
    schema={"title": {"type": "string"}}
)

# 观察页面
actions = await browser.observe("查找所有按钮")
```

## 🔧 配置说明

### Stagehand 环境模式

在 `main.py` 中可以设置使用本地或云端浏览器：

```python
# 使用本地浏览器（默认）
browser = BrowserAgent(env="LOCAL")

# 使用 Browserbase 云端浏览器
browser = BrowserAgent(env="BROWSERBASE")
```

### 模型 API Key

Stagehand 需要模型 API Key 来进行自然语言理解。支持：
- OpenAI API Key
- Anthropic API Key
- 其他兼容的模型 API

## 📚 参考文档

- [Stagehand v2 Python 安装文档](https://docs.stagehand.dev/v2/first-steps/installation#python)
- [Stagehand v2 快速开始](https://docs.stagehand.dev/v2/first-steps/quickstart)
- [Stagehand GitHub](https://github.com/browserbasehq/stagehand)

## ⚠️ 注意事项

1. **API Key 配置**：必须设置 `MODEL_API_KEY` 或 `OPENAI_API_KEY`
2. **本地浏览器**：使用 `LOCAL` 模式需要本地安装 Playwright 浏览器
3. **云端浏览器**：使用 `BROWSERBASE` 模式需要配置 Browserbase API Key

