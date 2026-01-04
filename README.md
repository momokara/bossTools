# Boss直聘自动化检索 Agent

一个基于 Stagehand 和硅基流动 LLM 的智能招聘平台自动化工具，支持通过自然语言搜索简历和岗位，并自动提取和导出数据。

## ✨ 功能特点

- 🤖 **自然语言交互**：使用自然语言描述搜索需求，AI 自动理解并执行
- 🔍 **智能搜索**：支持简历和岗位两种类型的搜索
- 📊 **多格式导出**：支持 JSON 和 CSV 格式导出
- 🎨 **美化界面**：使用 Rich 库提供美观的命令行界面
- 🧠 **AI 驱动**：集成硅基流动 DeepSeek-V3.2 模型进行意图理解
- 🌐 **浏览器自动化**：基于 Playwright，实现 Stagehand 风格的自然语言操作（act/extract/observe），支持自定义实现或官方 Stagehand SDK

## 📋 系统要求

- Python 3.8+
- 已安装 Playwright 浏览器（程序会自动安装）
- 可选：Anaconda 或 Miniconda（推荐使用 conda 环境）

## 🚀 快速开始

### 方式一：使用 Conda 环境（推荐）

#### 1. 自动安装 Conda 环境

```bash
# 运行自动安装脚本（默认环境名: webtools）
./setup_conda.sh
```

脚本会自动：
- 创建名为 `webtools` 的 conda 环境
- 安装 Python 3.10
- 安装所有项目依赖
- 安装 Playwright 浏览器

#### 2. 使用 Conda 环境运行

```bash
# 方式 1: 使用快速启动脚本（推荐）
./run_conda.sh -q "找北京的Python开发工程师岗位"

# 方式 2: 手动激活环境
./activate_conda.sh
python main.py -q "找北京的Python开发工程师岗位"
```

### 方式二：使用系统 Python

#### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

#### 2. 配置环境变量

复制环境变量模板文件：

```bash
cp env.example .env
```

编辑 `.env` 文件，填入您的配置：

```env
# 硅基流动 API 配置（已配置）
SIJI_API_KEY=sk-nrrqezprftqpnggqldkzqeiukixpssbyhdmgoftyspzvpecc
SIJI_API_URL=https://api.sijilow.com/v1
SIJI_MODEL=deepseek-ai/DeepSeek-V3.2

# Boss直聘登录凭据（请修改为您的账号）
BOSS_USERNAME=your_username_here
BOSS_PASSWORD=your_password_here
```

### 3. 运行程序

**使用 Conda 环境（推荐）：**
```bash
./run_conda.sh -q "找北京的Python开发工程师岗位，月薪2万以上" -t job
```

**使用系统 Python：**
```bash
python main.py
```

或者使用命令行参数：

```bash
# 搜索岗位
python main.py -q "找北京的Python开发工程师岗位，月薪2万以上" -t job

# 搜索简历
python main.py -q "找5年经验的Java开发工程师简历" -t resume -m 20

# 指定导出格式
python main.py -q "找Python岗位" -e json
```

## 📖 使用示例

### 基本用法

```bash
# 交互式运行
python main.py

# 指定查询
python main.py -q "找北京的Python开发工程师岗位"

# 限制结果数量
python main.py -q "找Java简历" -m 30

# 无头模式运行
python main.py -q "搜索岗位" --headless
```

### 自然语言查询示例

- `"找北京的Python开发工程师岗位，月薪2万以上"`
- `"搜索5年经验的Java开发工程师简历"`
- `"找上海的前端开发岗位，要求3年以上经验"`
- `"检索有React经验的简历"`

## 🛠️ 命令行选项

```
Options:
  -q, --query TEXT      自然语言搜索查询
  -t, --type [resume|job]  指定搜索类型
  -m, --max-results INT    最大结果数量
  -e, --export [json|csv|all]  导出格式
  --headless / --no-headless   无头浏览器模式
  --help                 显示帮助信息
```

## 📁 项目结构

```
网页操作脚本/
├── agents/              # Agent 模块
│   ├── browser_agent.py    # 浏览器自动化 Agent（Stagehand 风格）
│   └── llm_agent.py        # 硅基流动 LLM Agent
├── modules/             # 功能模块
│   ├── login.py            # 登录模块
│   ├── resume_search.py    # 简历检索模块
│   ├── job_search.py       # 岗位检索模块
│   └── data_export.py      # 数据导出模块
├── config/              # 配置
│   └── settings.py         # 配置管理
├── utils/               # 工具类
│   └── nlp_parser.py       # 自然语言解析
├── output/              # 输出目录（自动创建）
├── logs/                # 日志目录（自动创建）
├── main.py              # 主程序入口
├── requirements.txt     # 依赖列表
└── README.md           # 说明文档
```

## 🔧 技术栈

- **浏览器自动化**：Playwright
- **自然语言操作**：Stagehand 风格的 act/extract/observe（自定义实现，也可使用官方 Stagehand SDK）
- **LLM 集成**：硅基流动 API（DeepSeek-V3.2）
- **CLI 美化**：Rich + Click
- **数据处理**：Pandas
- **配置管理**：Pydantic + python-dotenv

> 💡 **关于 Stagehand**：本项目实现了 Stagehand 风格的自然语言操作。如需了解如何使用官方 Stagehand Python SDK，请参阅 [STAGEHAND_INTEGRATION.md](STAGEHAND_INTEGRATION.md)

## 📝 注意事项

1. **登录验证码**：如果遇到验证码，程序会暂停并等待您手动处理（120秒超时）
2. **浏览器窗口**：默认会打开浏览器窗口，可以使用 `--headless` 参数隐藏
3. **结果限制**：默认最多返回 50 条结果，可通过 `-m` 参数调整
4. **API 限制**：请注意硅基流动 API 的调用频率限制

## 🐛 故障排除

### 浏览器启动失败

```bash
# 重新安装 Playwright
playwright install chromium
```

### 登录失败

- 检查用户名和密码是否正确
- 检查是否有验证码需要处理
- 查看 `logs/` 目录下的日志文件

### API 调用失败

- 检查 API Key 是否正确
- 检查网络连接
- 查看日志文件了解详细错误信息

## 📄 许可证

本项目仅供学习和研究使用。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

