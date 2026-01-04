"""数据导出模块"""
import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger
import pandas as pd
from config.settings import settings


class DataExporter:
    """数据导出工具类"""
    
    def __init__(self, output_dir: Optional[Path] = None):
        """
        初始化导出器
        
        Args:
            output_dir: 输出目录，默认使用配置中的值
        """
        self.output_dir = output_dir or settings.output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def export_json(self, data: List[Dict[str, Any]], filename: Optional[str] = None) -> Path:
        """
        导出为 JSON 格式
        
        Args:
            data: 要导出的数据列表
            filename: 文件名，默认自动生成
            
        Returns:
            导出文件路径
        """
        if not filename:
            filename = f"results_{self.timestamp}.json"
        
        if not filename.endswith(".json"):
            filename += ".json"
        
        filepath = self.output_dir / filename
        
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"JSON 导出成功: {filepath} ({len(data)} 条记录)")
            return filepath
        except Exception as e:
            logger.error(f"JSON 导出失败: {e}")
            raise
    
    def export_csv(self, data: List[Dict[str, Any]], filename: Optional[str] = None) -> Path:
        """
        导出为 CSV 格式
        
        Args:
            data: 要导出的数据列表
            filename: 文件名，默认自动生成
            
        Returns:
            导出文件路径
        """
        if not data:
            logger.warning("数据为空，跳过 CSV 导出")
            return None
        
        if not filename:
            filename = f"results_{self.timestamp}.csv"
        
        if not filename.endswith(".csv"):
            filename += ".csv"
        
        filepath = self.output_dir / filename
        
        try:
            # 使用 pandas 导出，自动处理字段展平
            df = pd.DataFrame(data)
            
            # 处理嵌套字段（如 skills 列表）
            for col in df.columns:
                if df[col].dtype == 'object':
                    df[col] = df[col].apply(
                        lambda x: ', '.join(x) if isinstance(x, list) else str(x)
                    )
            
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            
            logger.info(f"CSV 导出成功: {filepath} ({len(data)} 条记录)")
            return filepath
        except Exception as e:
            logger.error(f"CSV 导出失败: {e}")
            raise
    
    def export_all(self, data: List[Dict[str, Any]], base_filename: Optional[str] = None) -> Dict[str, Path]:
        """
        导出为所有支持的格式
        
        Args:
            data: 要导出的数据列表
            base_filename: 基础文件名（不含扩展名）
            
        Returns:
            导出文件路径字典
        """
        if not base_filename:
            base_filename = f"results_{self.timestamp}"
        
        results = {}
        
        # 导出 JSON
        try:
            json_path = self.export_json(data, f"{base_filename}.json")
            results["json"] = json_path
        except Exception as e:
            logger.error(f"JSON 导出失败: {e}")
        
        # 导出 CSV
        try:
            csv_path = self.export_csv(data, f"{base_filename}.csv")
            if csv_path:
                results["csv"] = csv_path
        except Exception as e:
            logger.error(f"CSV 导出失败: {e}")
        
        return results
    
    def print_to_console(self, data: List[Dict[str, Any]], data_type: str = "数据", console=None):
        """
        在控制台美化输出数据
        
        Args:
            data: 要输出的数据列表
            data_type: 数据类型名称（如"简历"、"岗位"）
            console: Rich Console 实例（可选）
        """
        if not data:
            if console:
                console.print(f"\n[bold red]❌ 未找到 {data_type}[/bold red]")
            else:
                print(f"\n❌ 未找到 {data_type}")
            return
        
        if console:
            # 使用 Rich 美化输出
            from rich.table import Table
            from rich.panel import Panel
            from rich.text import Text
            
            console.print()
            text = Text()
            text.append(f"📊 找到 ", style="bold cyan")
            text.append(f"{len(data)}", style="bold yellow")
            text.append(f" 条{data_type}记录", style="bold cyan")
            
            panel = Panel(text, border_style="cyan", padding=(1, 2))
            console.print(panel)
            console.print()
            
            # 显示前10条详细记录
            for idx, item in enumerate(data[:10], 1):
                table = Table(title=f"{data_type} #{idx}", show_header=True, header_style="bold magenta")
                table.add_column("字段", style="cyan", no_wrap=True)
                table.add_column("值", style="green")
                
                for key, value in item.items():
                    if value:  # 只显示非空值
                        if isinstance(value, list):
                            value_str = ", ".join(str(v) for v in value)
                        else:
                            value_str = str(value)
                        
                        # 美化键名
                        key_display = key.replace("_", " ").title()
                        table.add_row(key_display, value_str)
                
                console.print(table)
                console.print()
            
            if len(data) > 10:
                console.print(f"[dim]... 还有 {len(data) - 10} 条记录，请查看导出文件[/dim]")
                console.print()
        else:
            # 普通输出
            print(f"\n{'='*80}")
            print(f"📊 找到 {len(data)} 条{data_type}记录")
            print(f"{'='*80}\n")
            
            for idx, item in enumerate(data, 1):
                print(f"【{data_type} #{idx}】")
                print("-" * 80)
                
                for key, value in item.items():
                    if value:  # 只显示非空值
                        if isinstance(value, list):
                            value_str = ", ".join(str(v) for v in value)
                        else:
                            value_str = str(value)
                        
                        # 美化键名
                        key_display = key.replace("_", " ").title()
                        print(f"  {key_display:15}: {value_str}")
                
                print()  # 空行分隔
            
            print(f"{'='*80}\n")

