# Stagehand 集成说明

本项目提供了两种使用 Stagehand 风格功能的方式：

## 方式一：使用自定义实现（当前默认）

我们已经在 `agents/browser_agent.py` 中实现了 Stagehand 风格的自然语言操作：
- `act()` - 使用自然语言执行操作
- `extract()` - 使用自然语言提取数据
- `observe()` - 发现页面可用操作

**优点**：
- ✅ 完全自定义，与硅基流动 LLM 深度集成
- ✅ 无需额外依赖
- ✅ 更好的控制权

**当前实现**：
```python
from agents.browser_agent import BrowserAgent
from agents.llm_agent import LLMAgent

llm = LLMAgent()
browser = BrowserAgent(llm_agent=llm)
await browser.start()

# 使用自定义实现
await browser.act("点击登录按钮")
result = await browser.extract("提取页面标题")
actions = await browser.observe("查找所有按钮")
```

## 方式二：使用官方 Stagehand Python SDK

根据 [Stagehand v2 Python 安装文档](https://docs.stagehand.dev/v2/first-steps/installation#python)，您也可以使用官方的 Stagehand Python 包。

### 安装官方 Stagehand

```bash
# 方式 1: 使用 pip
pip install stagehand

# 方式 2: 使用 uv (推荐)
uv add stagehand
```

### 配置环境变量

根据官方文档，需要配置以下环境变量：

```env
# 模型 API Key (支持 OpenAI, Anthropic 等)
MODEL_API_KEY=your_model_api_key

# 或使用 OPENAI_API_KEY
OPENAI_API_KEY=your_openai_api_key

# Browserbase 配置（可选，用于云端浏览器）
BROWSERBASE_API_KEY=your_browserbase_api_key
BROWSERBASE_PROJECT_ID=your_browserbase_project_id
```

### 使用官方 Stagehand

```python
import os
import asyncio
from stagehand import Stagehand

async def main():
    # 初始化 Stagehand
    stagehand = Stagehand(
        env="LOCAL",  # 或 "BROWSERBASE" 使用云端浏览器
        model_api_key=os.getenv("MODEL_API_KEY") or os.getenv("OPENAI_API_KEY")
    )
    
    await stagehand.init()
    page = stagehand.page
    
    # 导航到页面
    await page.goto("https://example.com")
    
    # 执行操作
    await page.act("点击登录按钮")
    
    # 提取结构化数据
    result = await page.extract({
        "instruction": "提取页面标题",
        "schema": {
            "title": {"type": "string"}
        }
    })
    
    print(result["title"])
    
    # 观察页面
    actions = await page.observe("查找所有可点击的按钮")
    print(actions)
    
    await stagehand.close()

if __name__ == "__main__":
    asyncio.run(main())
```

### 与硅基流动 LLM 集成

如果您想使用官方 Stagehand 但配合硅基流动的 LLM，需要确保 Stagehand 支持自定义 LLM 提供商。当前版本的 Stagehand 主要支持 OpenAI 和 Anthropic。

## 推荐方案

**对于本项目，推荐使用方式一（自定义实现）**，因为：

1. ✅ 已与硅基流动 DeepSeek-V3.2 模型深度集成
2. ✅ 无需额外 API 密钥（只需硅基流动 API）
3. ✅ 完全控制实现逻辑
4. ✅ 更好的错误处理和日志记录
5. ✅ 针对 Boss直聘网站优化的选择器和操作

## 切换使用官方 Stagehand

如果您想尝试使用官方 Stagehand：

1. **安装依赖**：
   ```bash
   pip install stagehand
   # 或在 requirements.txt 中取消注释 stagehand>=0.5.0
   ```

2. **更新配置**：
   - 添加 `MODEL_API_KEY` 或 `OPENAI_API_KEY` 到 `.env`
   - 可选：配置 `BROWSERBASE_API_KEY` 和 `BROWSERBASE_PROJECT_ID`

3. **修改代码**：
   - 可以在 `agents/browser_agent.py` 中添加官方 Stagehand 的适配层
   - 或创建新的 `agents/stagehand_official.py` 作为替代实现

## 参考文档

- [Stagehand v2 Python 安装文档](https://docs.stagehand.dev/v2/first-steps/installation#python)
- [Stagehand v2 快速开始](https://docs.stagehand.dev/v2/first-steps/quickstart)
- [Stagehand GitHub](https://github.com/browserbasehq/stagehand)

