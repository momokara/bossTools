"""配置管理模块"""
import os
import sys
from pathlib import Path
from typing import Optional, List, Tuple
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from dotenv import load_dotenv
from loguru import logger

# 加载环境变量
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    """应用配置"""
    
    # Stagehand 模型 API 配置
    model_api_key: str = Field(
        default="",
        env="MODEL_API_KEY",
        description="Stagehand 模型 API Key（优先使用）"
    )
    openai_api_key: str = Field(
        default="",
        env="OPENAI_API_KEY",
        description="OpenAI API Key（如果未设置 MODEL_API_KEY）"
    )
    
    # Browserbase 配置（可选）
    browserbase_api_key: str = Field(
        default="",
        env="BROWSERBASE_API_KEY",
        description="Browserbase API Key（用于云端浏览器）"
    )
    browserbase_project_id: str = Field(
        default="",
        env="BROWSERBASE_PROJECT_ID",
        description="Browserbase Project ID"
    )
    
    # 硅基流动 API 配置（用于自然语言理解和数据提取）
    siji_api_key: str = Field(
        default="",
        env="SIJI_API_KEY",
        description="硅基流动 API Key（必需）"
    )
    siji_api_url: str = Field(
        default="https://api.siliconflow.cn/v1",
        env="SIJI_API_URL",
        description="硅基流动 API 端点"
    )
    siji_model: str = Field(
        default="",
        env="SIJI_MODEL",
        description="使用的模型名称（必需）"
    )
    
    # 视觉模型配置（用于OCR提取字体图标文本）
    vision_model: str = Field(
        default="Qwen/Qwen2-VL-7B-Instruct",
        env="VISION_MODEL",
        description="视觉模型名称（用于OCR提取，推荐使用Qwen/Qwen2-VL-7B-Instruct或Qwen/Qwen2-VL-72B-Instruct）"
    )
    use_vision_ocr: bool = Field(
        default=True,
        env="USE_VISION_OCR",
        description="是否使用视觉模型OCR提取字体图标文本（当文本提取失败时自动使用）"
    )
    use_ai_clean_text: bool = Field(
        default=True,
        env="USE_AI_CLEAN_TEXT",
        description="是否使用AI清理文本中的水印、广告等无关信息"
    )
    
    # Boss直聘配置（可选，如果使用手动登录则不需要）
    boss_username: str = Field(
        default="",
        env="BOSS_USERNAME",
        description="Boss直聘用户名（可选，手动登录时不需要）"
    )
    boss_password: str = Field(
        default="",
        env="BOSS_PASSWORD",
        description="Boss直聘密码（可选，手动登录时不需要）"
    )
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
    login_wait_timeout: int = Field(
        default=300,
        env="LOGIN_WAIT_TIMEOUT",
        description="等待手动登录的超时时间（秒），默认5分钟"
    )
    
    # 导出配置
    output_dir: Path = Field(
        default=Path("output"),
        env="OUTPUT_DIR",
        description="输出目录"
    )
    
    @field_validator('siji_api_key', 'siji_model', mode='after')
    @classmethod
    def validate_required_fields(cls, v: str, info) -> str:
        """验证必需字段不能为空"""
        field_name = info.field_name
        if not v or v.strip() == "":
            raise ValueError(
                f"配置错误: {field_name} 不能为空！\n"
                f"请在 .env 文件中填写正确的 {field_name.upper()} 值。"
            )
        return v.strip()
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        protected_namespaces = ('settings_',)  # 修复 pydantic 警告


def validate_config() -> Tuple[bool, List[str]]:
    """
    验证配置是否完整
    
    Returns:
        (是否有效, 错误消息列表)
    """
    errors = []
    env_path = Path(__file__).parent.parent / ".env"
    
    # 检查 .env 文件是否存在
    if not env_path.exists():
        errors.append(f"❌ 配置文件不存在: {env_path}")
        errors.append(f"   请从 env.example 复制并创建 .env 文件：")
        errors.append(f"   cp env.example .env")
        return False, errors
    
    # 检查必需配置项（只检查 LLM 相关配置）
    required_fields = {
        "SIJI_API_KEY": "硅基流动 API Key",
        "SIJI_MODEL": "使用的模型名称",
    }
    
    # 读取 .env 文件内容
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            env_content = f.read()
    except Exception as e:
        errors.append(f"❌ 无法读取配置文件: {e}")
        return False, errors
    
        # 检查每个必需字段
        for env_key, desc in required_fields.items():
            # 检查是否在文件中定义
            if f"{env_key}=" not in env_content:
                errors.append(f"❌ 缺少配置项: {env_key} ({desc})")
                continue
            
            # 提取值
            for line in env_content.split('\n'):
                line = line.strip()
                if line.startswith(f"{env_key}=") and not line.startswith('#'):
                    value = line.split('=', 1)[1].strip()
                    if not value:
                        errors.append(
                            f"❌ 配置项 {env_key} ({desc}) 未正确填写\n"
                            f"   当前值: (空)\n"
                            f"   请在 .env 文件中填写正确的值"
                        )
                    break
    
    return len(errors) == 0, errors


def print_config_errors(errors: List[str]):
    """打印配置错误信息"""
    print("")
    print("=" * 80)
    print("❌ 配置验证失败")
    print("=" * 80)
    print("")
    for error in errors:
        print(error)
        print("")
    print("=" * 80)
    print("")
    print("📝 配置说明:")
    print("   1. 请确保 .env 文件存在于项目根目录")
    print("   2. 所有标记为（必需）的配置项都必须填写")
    print("   3. 可以参考 env.example 文件了解配置格式")
    print("")
    env_path = Path(__file__).parent.parent / ".env"
    print(f"   配置文件路径: {env_path}")
    print("")


# 全局配置实例
# 先进行基础验证，提供友好的错误提示
is_valid, errors = validate_config()
if not is_valid:
    print_config_errors(errors)
    logger.error("配置验证失败，程序无法继续运行")
    sys.exit(1)

# 然后创建 Settings 实例（会进行字段级验证）
try:
    settings = Settings()
except Exception as e:
    # 如果字段验证失败，提取并显示错误信息
    error_str = str(e)
    if "配置错误" in error_str or "validation errors" in error_str:
        # Pydantic 验证错误，提取具体错误信息
        import re
        error_messages = []
        
        # 提取每个字段的错误
        if "Value error" in error_str:
            # 匹配配置错误信息
            matches = re.findall(r'配置错误: (\w+) 不能为空！', error_str)
            for field in matches:
                field_upper = field.upper()
                field_desc = {
                    "siji_api_key": "硅基流动 API Key",
                    "siji_model": "使用的模型名称",
                }.get(field, field)
                error_messages.append(
                    f"❌ 配置项 {field_upper} ({field_desc}) 未正确填写\n"
                    f"   请在 .env 文件中填写正确的值"
                )
        
        if error_messages:
            print_config_errors(error_messages)
        else:
            logger.error(f"配置加载失败: {e}")
            print("程序无法继续运行，请修复配置后重试。")
    else:
        logger.error(f"配置加载失败: {e}")
        print("程序无法继续运行，请修复配置后重试。")
    sys.exit(1)

# 确保输出目录存在
settings.output_dir.mkdir(parents=True, exist_ok=True)

# 配置加载成功提示
logger.info("✅ 配置加载成功")
logger.debug(f"   API URL: {settings.siji_api_url}")
logger.debug(f"   模型: {settings.siji_model}")
logger.debug(f"   输出目录: {settings.output_dir}")

