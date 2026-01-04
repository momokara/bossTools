"""Boss直聘自动化检索 Agent - Web 界面"""
import asyncio
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Template
from pydantic import BaseModel
from loguru import logger

from config.settings import settings
from agents.stagehand_browser_agent import StagehandBrowserAgent as BrowserAgent
from agents.llm_agent import LLMAgent
from modules.login import BossLogin
from modules.resume_search import ResumeSearch
from modules.job_search import JobSearch
from modules.data_export import DataExporter
from utils.nlp_parser import normalize_search_params, validate_search_params


# 创建 FastAPI 应用
app = FastAPI(title="Boss直聘自动化检索 Agent", version="1.0.0")

# 配置模板和静态文件
templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)

# 确保输出目录在 static 下存在
output_static_dir = static_dir / "output"
output_static_dir.mkdir(parents=True, exist_ok=True)
# 同时链接到 settings.output_dir
import shutil
if not Path(settings.output_dir).exists():
    Path(settings.output_dir).mkdir(parents=True, exist_ok=True)

# 读取 HTML 模板
def get_template():
    template_path = templates_dir / "index.html"
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()

# 挂载静态文件
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# 全局状态
search_tasks: Dict[str, Dict[str, Any]] = {}


class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str
    search_type: Optional[str] = None
    max_results: Optional[int] = None


async def run_search_async(
    task_id: str,
    query: str,
    search_type: Optional[str] = None,
    max_results: Optional[int] = None
) -> Dict[str, Any]:
    """异步执行搜索任务"""
    browser = None
    llm = None
    
    try:
        search_tasks[task_id]["status"] = "initializing"
        search_tasks[task_id]["message"] = "正在初始化浏览器..."
        
        # 初始化组件
        llm = LLMAgent()
        browser = BrowserAgent(env="LOCAL")
        await browser.start()
        
        search_tasks[task_id]["status"] = "logging_in"
        search_tasks[task_id]["message"] = "正在检查登录状态..."
        
        # 检查登录状态
        login = BossLogin(browser)
        await browser.navigate(settings.boss_base_url)
        await asyncio.sleep(2)
        
        login_success = await login.ensure_logged_in()
        if not login_success:
            search_tasks[task_id]["status"] = "error"
            search_tasks[task_id]["message"] = "登录失败或超时，请手动完成登录后重试"
            return {
                "success": False,
                "error": "登录失败或超时"
            }
        
        search_tasks[task_id]["status"] = "analyzing"
        search_tasks[task_id]["message"] = "正在分析搜索意图..."
        
        # 分析搜索意图
        search_params_dict = await llm.parse_search_intent(query)
        search_params = normalize_search_params(search_params_dict)
        
        if not validate_search_params(search_params):
            search_tasks[task_id]["status"] = "error"
            search_tasks[task_id]["message"] = "搜索参数验证失败"
            return {
                "success": False,
                "error": "搜索参数验证失败"
            }
        
        # 如果指定了搜索类型，覆盖 LLM 解析的结果
        if search_type:
            search_params.type = search_type
        
        max_results = max_results or settings.max_search_results
        
        search_tasks[task_id]["status"] = "searching"
        search_tasks[task_id]["message"] = f"正在搜索{search_params.type}..."
        search_tasks[task_id]["search_type"] = search_params.type
        
        # 执行搜索
        results = []
        data_type = ""
        if search_params.type == "resume":
            data_type = "简历"
            resume_search = ResumeSearch(browser, llm)
            results = await resume_search.search(search_params, max_results)
        else:
            data_type = "岗位"
            job_search = JobSearch(browser, llm)
            results = await job_search.search(search_params, max_results)
        
        search_tasks[task_id]["status"] = "exporting"
        search_tasks[task_id]["message"] = "正在整理结果..."
        
        # 导出数据
        exporter = DataExporter()
        timestamp = exporter.timestamp
        
        json_file = f"{data_type}_{search_params.type}_{timestamp}.json"
        csv_file = f"{data_type}_{search_params.type}_{timestamp}.csv"
        
        json_path = Path(settings.output_dir) / json_file
        csv_path = Path(settings.output_dir) / csv_file
        
        exporter.export_json(results, json_file)
        exporter.export_csv(results, csv_file)
        
        # 同时复制到 static/output 目录以便 Web 访问
        static_json = output_static_dir / json_file
        static_csv = output_static_dir / csv_file
        if json_path.exists():
            shutil.copy2(json_path, static_json)
        if csv_path.exists():
            shutil.copy2(csv_path, static_csv)
        
        search_tasks[task_id]["status"] = "completed"
        search_tasks[task_id]["message"] = f"搜索完成！共找到 {len(results)} 条{data_type}记录"
        search_tasks[task_id]["results"] = results
        search_tasks[task_id]["count"] = len(results)
        search_tasks[task_id]["data_type"] = data_type
        search_tasks[task_id]["json_file"] = json_file
        search_tasks[task_id]["csv_file"] = csv_file
        search_tasks[task_id]["completed_at"] = datetime.now().isoformat()
        
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "data_type": data_type,
            "json_file": json_file,
            "csv_file": csv_file
        }
        
    except Exception as e:
        logger.exception(f"搜索任务 {task_id} 失败")
        search_tasks[task_id]["status"] = "error"
        search_tasks[task_id]["message"] = f"搜索失败: {str(e)}"
        search_tasks[task_id]["error"] = str(e)
        return {
            "success": False,
            "error": str(e)
        }
    finally:
        if browser:
            await browser.close()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """首页"""
    template_content = get_template()
    template = Template(template_content)
    html = template.render(title="Boss直聘自动化检索 Agent")
    return HTMLResponse(content=html)


@app.post("/api/search")
async def search(
    query: str = Form(...),
    search_type: Optional[str] = Form(None),
    max_results: Optional[int] = Form(None)
):
    """启动搜索任务"""
    import uuid
    task_id = str(uuid.uuid4())
    
    # 初始化任务状态
    search_tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "message": "任务已创建",
        "created_at": datetime.now().isoformat(),
        "query": query,
        "search_type": search_type,
        "max_results": max_results
    }
    
    # 异步执行搜索
    asyncio.create_task(run_search_async(task_id, query, search_type, max_results))
    
    return JSONResponse({
        "success": True,
        "task_id": task_id,
        "message": "搜索任务已启动"
    })


@app.get("/api/task/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    if task_id not in search_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = search_tasks[task_id]
    return JSONResponse(task)


@app.get("/api/tasks")
async def list_tasks():
    """列出所有任务"""
    return JSONResponse({
        "tasks": list(search_tasks.values())
    })


class ChatRequest(BaseModel):
    """对话请求模型"""
    message: str
    jobs_data: List[Dict[str, Any]]


@app.post("/api/chat")
async def chat_with_llm(request: ChatRequest):
    """与LLM对话，基于岗位数据进行分析"""
    try:
        if not request.jobs_data or len(request.jobs_data) == 0:
            return JSONResponse({
                "success": False,
                "error": "没有岗位数据可供分析"
            })
        
        # 初始化LLM Agent
        llm = LLMAgent()
        
        # 构建系统提示，包含岗位数据上下文
        jobs_summary = f"当前共有 {len(request.jobs_data)} 个岗位数据。"
        
        # 构建岗位数据摘要（避免token过多）
        jobs_context = []
        for i, job in enumerate(request.jobs_data[:50]):  # 限制最多50个岗位
            job_info = f"岗位{i+1}: {job.get('title', '未知')}, 公司: {job.get('company', '未知')}, 地点: {job.get('location', '未知')}, 薪资: {job.get('salary', '未知')}"
            if job.get('description'):
                job_info += f", 描述: {job.get('description', '')[:200]}"
            jobs_context.append(job_info)
        
        system_message = f"""你是一个专业的招聘数据分析助手。用户提供了以下岗位数据：

{jobs_summary}

岗位列表：
{chr(10).join(jobs_context)}

请基于这些岗位数据回答用户的问题。你可以：
1. 分析薪资分布和趋势
2. 总结热门技能要求
3. 分析公司分布
4. 推荐合适的岗位
5. 回答关于岗位数据的任何问题

请用中文回答，回答要专业、准确、有用。"""
        
        user_message = request.message
        
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message}
        ]
        
        # 调用LLM
        response = await llm.chat(messages, temperature=0.7)
        
        return JSONResponse({
            "success": True,
            "response": response
        })
        
    except Exception as e:
        logger.exception(f"对话处理失败: {e}")
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

