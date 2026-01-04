"""Boss直聘自动化检索 Agent - 主程序"""
import asyncio
import sys
from pathlib import Path
from typing import Optional
from loguru import logger
import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from config.settings import settings
# 使用官方 Stagehand SDK
from agents.stagehand_browser_agent import StagehandBrowserAgent as BrowserAgent
from agents.llm_agent import LLMAgent
from modules.login import BossLogin
from modules.resume_search import ResumeSearch
from modules.job_search import JobSearch
from modules.data_export import DataExporter
from utils.nlp_parser import normalize_search_params, validate_search_params


# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/app_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="7 days",
    level="DEBUG"
)

console = Console()


def print_welcome():
    """打印欢迎界面"""
    welcome_text = Text()
    welcome_text.append("🤖 Boss直聘自动化检索 Agent\n", style="bold cyan")
    welcome_text.append("=" * 60 + "\n", style="dim")
    welcome_text.append("功能特点：\n", style="bold yellow")
    welcome_text.append("  • 自然语言搜索简历和岗位\n", style="green")
    welcome_text.append("  • 智能筛选和数据提取\n", style="green")
    welcome_text.append("  • 多格式导出结果\n", style="green")
    welcome_text.append("  • 基于 Stagehand 和硅基流动 LLM\n", style="green")
    
    panel = Panel(
        welcome_text,
        title="[bold cyan]欢迎使用[/bold cyan]",
        border_style="cyan",
        padding=(1, 2)
    )
    console.print(panel)
    console.print()


def print_config_info():
    """打印配置信息"""
    config_table = Table(title="📋 当前配置", show_header=True, header_style="bold magenta")
    config_table.add_column("配置项", style="cyan", no_wrap=True)
    config_table.add_column("值", style="green")
    
    config_table.add_row("LLM 模型", settings.siji_model)
    config_table.add_row("API 端点", settings.siji_api_url)
    config_table.add_row("目标网站", settings.boss_base_url)
    config_table.add_row("最大结果数", str(settings.max_search_results))
    config_table.add_row("输出目录", str(settings.output_dir))
    
    console.print(config_table)
    console.print()


async def run_search_agent(
    query: str,
    search_type: Optional[str] = None,
    max_results: Optional[int] = None,
    export_format: str = "all"
):
    """运行搜索 Agent"""
    
    browser = None
    llm = None
    
    try:
        # 初始化组件
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task1 = progress.add_task("🔧 初始化浏览器...", total=None)
            llm = LLMAgent()
            # 使用官方 Stagehand SDK（不再需要传递 llm_agent）
            browser = BrowserAgent(env="LOCAL")  # 或使用 "BROWSERBASE" 使用云端浏览器
            await browser.start()
            progress.update(task1, completed=True)
            
            task2 = progress.add_task("🔐 检查登录状态...", total=None)
            login = BossLogin(browser)
            
            # 先导航到首页检查登录状态
            await browser.navigate(settings.boss_base_url)
            await asyncio.sleep(2)
            
            # 确保已登录（如果未登录会自动跳转并等待）
            login_success = await login.ensure_logged_in()
            if not login_success:
                console.print("[bold red]❌ 登录失败或超时，程序退出[/bold red]")
                console.print("[yellow]提示：请手动完成登录后重新运行程序[/yellow]")
                return
            
            progress.update(task2, completed=True)
            
            task3 = progress.add_task("🧠 分析搜索意图...", total=None)
            search_params_dict = await llm.parse_search_intent(query)
            search_params = normalize_search_params(search_params_dict)
            
            if not validate_search_params(search_params):
                console.print("[bold red]❌ 搜索参数验证失败[/bold red]")
                return
            
            # 如果指定了搜索类型，覆盖 LLM 解析的结果
            if search_type:
                search_params.type = search_type
            
            progress.update(task3, completed=True)
            
            # 显示解析结果
            console.print()
            params_table = Table(title="🔍 搜索参数解析", show_header=True, header_style="bold blue")
            params_table.add_column("参数", style="cyan")
            params_table.add_column("值", style="yellow")
            params_table.add_row("搜索类型", "简历" if search_params.type == "resume" else "岗位")
            params_table.add_row("关键词", search_params.keywords or search_params.position)
            if search_params.skills:
                params_table.add_row("技能", ", ".join(search_params.skills))
            if search_params.location:
                params_table.add_row("地点", search_params.location)
            if search_params.experience:
                params_table.add_row("经验要求", search_params.experience)
            if search_params.salary_min or search_params.salary_max:
                salary_range = f"{search_params.salary_min or '不限'}-{search_params.salary_max or '不限'}"
                params_table.add_row("薪资范围", salary_range)
            console.print(params_table)
            console.print()
            
            # 执行搜索
            results = []
            if search_params.type == "resume":
                task4 = progress.add_task("👤 搜索简历...", total=None)
                resume_search = ResumeSearch(browser, llm)
                results = await resume_search.search(search_params, max_results)
                data_type = "简历"
                progress.update(task4, completed=True)
            else:
                task4 = progress.add_task("💼 搜索岗位...", total=None)
                job_search = JobSearch(browser, llm)
                results = await job_search.search(search_params, max_results)
                data_type = "岗位"
                progress.update(task4, completed=True)
            
            # 导出数据
            if results:
                task5 = progress.add_task("💾 导出数据...", total=None)
                exporter = DataExporter()
                
                if export_format in ["json", "all"]:
                    exporter.export_json(results, f"{data_type}_{search_params.type}_{exporter.timestamp}.json")
                if export_format in ["csv", "all"]:
                    exporter.export_csv(results, f"{data_type}_{search_params.type}_{exporter.timestamp}.csv")
                
                # 控制台输出
                exporter.print_to_console(results, data_type, console)
                
                progress.update(task5, completed=True)
                
                console.print(f"[bold green]✅ 搜索完成！共找到 {len(results)} 条{data_type}记录[/bold green]")
                console.print(f"[dim]📁 文件已保存到: {settings.output_dir}[/dim]")
            else:
                console.print("[bold yellow]⚠️  未找到任何结果[/bold yellow]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  用户中断操作[/yellow]")
    except Exception as e:
        console.print(f"[bold red]❌ 错误: {e}[/bold red]")
        logger.exception("运行出错")
    finally:
        # 清理资源
        if browser:
            await browser.close()
        if llm:
            await llm.close()
        console.print("\n[dim]👋 再见！[/dim]")


@click.command()
@click.option(
    "--query", "-q",
    prompt="请输入搜索查询（自然语言）",
    help="自然语言搜索查询，例如：'找5年经验的Python开发工程师简历' 或 '搜索北京月薪2万的Java岗位'"
)
@click.option(
    "--type", "-t",
    type=click.Choice(["resume", "job"], case_sensitive=False),
    default=None,
    help="指定搜索类型：resume（简历）或 job（岗位），如果不指定将由 AI 自动判断"
)
@click.option(
    "--max-results", "-m",
    type=int,
    default=None,
    help=f"最大结果数量（默认：{settings.max_search_results}）"
)
@click.option(
    "--export", "-e",
    type=click.Choice(["json", "csv", "all"], case_sensitive=False),
    default="all",
    help="导出格式：json、csv 或 all（默认：all）"
)
@click.option(
    "--headless/--no-headless",
    default=None,
    help="是否使用无头浏览器模式"
)
def main(query, type, max_results, export, headless):
    """Boss直聘自动化检索 Agent
    
    通过自然语言查询搜索简历和岗位，支持智能筛选和多格式导出。
    """
    # 打印欢迎界面
    print_welcome()
    
    # 显示配置信息
    print_config_info()
    
    # 如果指定了 headless，更新配置
    if headless is not None:
        settings.browser_headless = headless
    
    # 运行搜索
    asyncio.run(run_search_agent(
        query=query,
        search_type=type,
        max_results=max_results,
        export_format=export
    ))


if __name__ == "__main__":
    # 确保必要的目录存在
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    Path("logs").mkdir(parents=True, exist_ok=True)
    Path("screenshots").mkdir(parents=True, exist_ok=True)
    
    # 运行主程序
    main()

