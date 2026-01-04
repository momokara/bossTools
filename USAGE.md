# 使用指南

## 快速开始

### 1. 安装和配置

```bash
# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium

# 配置环境变量
cp env.example .env
# 编辑 .env 文件，填入您的 Boss直聘账号信息
```

### 2. 基本使用

```bash
# 交互式运行（会提示输入搜索查询）
python main.py

# 直接指定查询
python main.py -q "找北京的Python开发工程师岗位"

# 使用启动脚本
./run.sh -q "搜索Java简历"
```

## 使用示例

### 搜索岗位

```bash
# 简单搜索
python main.py -q "找Python开发工程师岗位"

# 带条件的搜索
python main.py -q "找北京的Python开发工程师岗位，月薪2万以上，3年以上经验"

# 限制结果数量
python main.py -q "找前端开发岗位" -m 20

# 只导出 JSON
python main.py -q "找后端开发岗位" -e json
```

### 搜索简历

```bash
# 搜索简历
python main.py -q "找5年经验的Java开发工程师简历" -t resume

# 带技能要求
python main.py -q "找有React经验的简历" -t resume

# 限制数量并导出 CSV
python main.py -q "找Python简历" -t resume -m 30 -e csv
```

### 高级用法

```bash
# 无头模式运行（不显示浏览器窗口）
python main.py -q "搜索岗位" --headless

# 完整参数示例
python main.py \
  -q "找北京的Python开发工程师岗位，月薪2万以上" \
  -t job \
  -m 50 \
  -e all \
  --headless
```

## 自然语言查询示例

程序支持灵活的自然语言查询，以下是一些示例：

### 岗位搜索

- `"找北京的Python开发工程师岗位"`
- `"搜索上海月薪2万的Java岗位"`
- `"找3年以上经验的前端开发岗位"`
- `"找远程工作的全栈工程师岗位"`
- `"搜索大厂的后端开发岗位"`

### 简历搜索

- `"找5年经验的Java开发工程师简历"`
- `"搜索有React经验的简历"`
- `"找熟悉Python和Django的简历"`
- `"找本科学历的前端工程师简历"`
- `"搜索有大数据经验的简历"`

## 输出格式

### 控制台输出

程序会在控制台以表格形式显示搜索结果，包括：
- 搜索参数解析结果
- 找到的记录数量
- 每条记录的详细信息

### 文件导出

所有结果会自动导出到 `output/` 目录：

- **JSON 格式**：`岗位_job_20241201_120000.json`
- **CSV 格式**：`岗位_job_20241201_120000.csv`

文件命名格式：`{类型}_{搜索类型}_{时间戳}.{扩展名}`

## 命令行选项说明

| 选项 | 简写 | 说明 | 示例 |
|------|------|------|------|
| `--query` | `-q` | 自然语言搜索查询（必需） | `-q "找Python岗位"` |
| `--type` | `-t` | 搜索类型：resume 或 job | `-t job` |
| `--max-results` | `-m` | 最大结果数量 | `-m 30` |
| `--export` | `-e` | 导出格式：json, csv, all | `-e json` |
| `--headless` | - | 无头浏览器模式 | `--headless` |
| `--no-headless` | - | 显示浏览器窗口（默认） | `--no-headless` |

## 常见问题

### Q: 登录时遇到验证码怎么办？

A: 程序会暂停并等待您手动处理验证码（120秒超时）。请在新打开的浏览器窗口中完成验证。

### Q: 搜索结果为空？

A: 检查以下几点：
1. 搜索关键词是否准确
2. 是否已正确登录
3. 查看 `logs/` 目录下的日志文件了解详情

### Q: 如何提高搜索准确性？

A: 
- 使用更具体的搜索词
- 指定搜索类型（`-t resume` 或 `-t job`）
- 在自然语言查询中包含更多细节（地点、薪资、经验等）

### Q: 浏览器启动失败？

A: 运行以下命令重新安装：
```bash
playwright install chromium
```

### Q: API 调用失败？

A: 检查：
1. `.env` 文件中的 API Key 是否正确
2. 网络连接是否正常
3. 查看日志文件了解详细错误

## 日志和调试

- **控制台日志**：实时显示在终端
- **文件日志**：保存在 `logs/app_YYYY-MM-DD.log`
- **截图**：错误时自动保存在 `screenshots/` 目录

查看日志：
```bash
# 查看今天的日志
cat logs/app_$(date +%Y-%m-%d).log

# 查看最新日志
tail -f logs/app_$(date +%Y-%m-%d).log
```

## 性能优化建议

1. **使用无头模式**：如果不需要看到浏览器操作，使用 `--headless` 可以更快
2. **限制结果数量**：使用 `-m` 参数限制结果数量可以加快搜索速度
3. **合理使用筛选**：在自然语言查询中包含更多筛选条件可以减少需要处理的数据量

