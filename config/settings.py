"""配置管理模块"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

# 加载环境变量
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    """应用配置"""
    
    # 硅基流动 API 配置
    siji_api_key: str = Field(..., env="SIJI_API_KEY", description="硅基流动 API Key")
    siji_api_url: str = Field(
        default="https://api.sijilow.com/v1",
        env="SIJI_API_URL",
        description="硅基流动 API 端点"
    )
    siji_model: str = Field(..., env="SIJI_MODEL", description="使用的模型名称")
    
    # Boss直聘配置
    boss_username: str = Field(..., env="BOSS_USERNAME", description="Boss直聘用户名")
    boss_password: str = Field(..., env="BOSS_PASSWORD", description="Boss直聘密码")
    boss_base_url: str = Field(
        default="https://www.zhipin.com",
        env="BOSS_BASE_URL",
        description="Boss直聘网站地址"
    )
    
    # 浏览器配置
    browser_headless: bool = Field(
        default=False,
        env="BROWSER_HEADLESS",
        description="是否使用无头浏览器"
    )
    browser_timeout: int = Field(
        default=30000,
        env="BROWSER_TIMEOUT",
        description="浏览器操作超时时间（毫秒）"
    )
    
    # 搜索配置
    max_search_results: int = Field(
        default=50,
        env="MAX_SEARCH_RESULTS",
        description="最大搜索结果数量"
    )
    search_timeout: int = Field(
        default=60,
        env="SEARCH_TIMEOUT",
        description="搜索超时时间（秒）"
    )
    
    # 导出配置
    output_dir: Path = Field(
        default=Path("output"),
        env="OUTPUT_DIR",
        description="输出目录"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# 全局配置实例
settings = Settings()

# 确保输出目录存在
settings.output_dir.mkdir(parents=True, exist_ok=True)

