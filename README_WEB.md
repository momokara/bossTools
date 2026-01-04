# Boss直聘自动化检索 Agent - Web 界面使用说明

## 功能特点

- 🌐 **Web 界面**：美观的 Web 界面，支持浏览器访问
- 🔍 **自然语言搜索**：使用自然语言描述搜索需求
- 📊 **实时状态**：实时显示搜索任务状态和进度
- 📥 **结果下载**：支持下载 JSON 和 CSV 格式的结果文件
- 🎨 **现代化 UI**：采用渐变色彩和响应式设计

## 快速开始

### 1. 安装依赖

```bash
# 如果还未安装依赖，请先运行
./setup_conda.sh
```

### 2. 配置环境变量

编辑 `.env` 文件，填入必要的配置：

```bash
# 硅基流动 API 配置（必须）
SIJI_API_KEY=sk-你的API密钥
SIJI_API_URL=https://api.sijilow.com/v1
SIJI_MODEL=deepseek-ai/DeepSeek-V3.2

# Boss直聘登录凭据（必须）
BOSS_USERNAME=你的用户名
BOSS_PASSWORD=你的密码
```

### 3. 启动 Web 服务器

```bash
./run_web.sh
```

或者手动启动：

```bash
conda activate webtools
python web_app.py
```

### 4. 访问 Web 界面

打开浏览器访问：**http://localhost:8000**

## 使用说明

### 搜索操作

1. **输入搜索查询**：在搜索框中输入自然语言查询，例如：
   - "找北京的Python开发工程师岗位"
   - "搜索有3年经验的Java开发简历"
   - "广州AI全栈开发工程师"

2. **选择搜索类型**（可选）：
   - 自动识别：由 AI 自动判断是搜索岗位还是简历
   - 岗位：强制搜索岗位
   - 简历：强制搜索简历

3. **设置最大结果数**（可选）：
   - 默认 50 条
   - 可自定义 1-100 条

4. **点击"开始搜索"**：系统将开始执行搜索任务

### 查看结果

- **实时状态**：页面会实时显示任务状态（初始化中、登录中、搜索中、导出中、完成）
- **搜索结果**：完成后会显示前 10 条结果预览
- **下载文件**：可以下载完整的 JSON 或 CSV 格式结果文件

## API 接口

### 启动搜索任务

```http
POST /api/search
Content-Type: application/x-www-form-urlencoded

query=找北京的Python开发工程师岗位&search_type=job&max_results=20
```

### 查询任务状态

```http
GET /api/task/{task_id}
```

### 列出所有任务

```http
GET /api/tasks
```

## 文件结构

```
网页操作脚本/
├── web_app.py              # Web 应用主文件
├── templates/
│   └── index.html          # 前端页面模板
├── static/
│   └── output/             # 输出文件目录（可通过 Web 访问）
└── output/                 # 主要输出目录
```

## 注意事项

1. **首次登录**：首次使用时需要手动完成登录，包括处理验证码
2. **网络连接**：确保网络连接正常，能够访问 Boss直聘 和硅基流动 API
3. **浏览器窗口**：搜索过程中会打开浏览器窗口，请不要关闭
4. **任务并发**：目前支持单个任务执行，新的搜索会覆盖之前的任务

## 故障排查

### 1. 无法访问 Web 界面

- 检查端口 8000 是否被占用
- 确认防火墙设置允许访问

### 2. 搜索失败

- 检查 `.env` 文件配置是否正确
- 查看终端日志输出，了解具体错误信息
- 确认 Boss直聘 账号登录状态

### 3. 结果文件无法下载

- 检查 `static/output/` 目录权限
- 确认文件是否已成功导出到 `output/` 目录

## 技术栈

- **后端**：FastAPI + Python 3.10+
- **前端**：原生 HTML/CSS/JavaScript
- **浏览器自动化**：Stagehand + Playwright
- **LLM**：硅基流动 API

## 更新日志

### v1.0.0 (2026-01-04)
- ✨ 初始版本
- 🌐 Web 界面支持
- 🔍 自然语言搜索
- 📊 实时任务状态
- 📥 结果下载功能

