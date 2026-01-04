"""基于官方 Stagehand Python SDK 的浏览器自动化 Agent"""
import asyncio
import os
from pathlib import Path
from typing import Optional, Dict, Any, List
from loguru import logger
from stagehand import Stagehand
from config.settings import settings


class StagehandBrowserAgent:
    """基于官方 Stagehand Python SDK 的浏览器自动化 Agent
    
    使用官方 Stagehand SDK 提供自然语言操作接口：
    - act(): 使用自然语言执行操作
    - extract(): 使用自然语言提取结构化数据
    - observe(): 发现页面上的可用操作
    """
    
    def __init__(self, headless: Optional[bool] = None, env: str = "LOCAL"):
        """
        初始化浏览器 Agent
        
        Args:
            headless: 是否使用无头模式（仅 LOCAL 模式有效）
            env: 环境类型，"LOCAL" 或 "BROWSERBASE"
        """
        self.headless = headless if headless is not None else settings.browser_headless
        self.env = env
        self.stagehand: Optional[Stagehand] = None
        self.page = None
        self.screenshots_dir = Path("screenshots")
        self.screenshots_dir.mkdir(exist_ok=True)
        
        # 获取硅基流动 API Key（优先使用硅基流动的配置）
        self.model_api_key = (
            settings.siji_api_key or
            os.getenv("MODEL_API_KEY") or 
            os.getenv("OPENAI_API_KEY") or 
            ""
        )
        
        # 设置硅基流动 API 地址（通过环境变量让 Stagehand/litellm 使用）
        self.api_base_url = settings.siji_api_url
        self.model_name = settings.siji_model
        
        # 配置环境变量以便 Stagehand/litellm 使用硅基流动 API
        # litellm 支持通过环境变量配置自定义端点
        # 注意：litellm 使用 OPENAI_API_BASE 和 OPENAI_API_KEY
        if self.model_api_key:
            # 设置 litellm 环境变量
            os.environ["OPENAI_API_BASE"] = self.api_base_url
            os.environ["OPENAI_API_KEY"] = self.model_api_key
            # litellm 可能还需要设置模型映射（通过环境变量或代码配置）
            # 对于自定义端点，可能需要设置 LITELLM_CUSTOM_LLM_PROVIDER 等
            
            logger.info(f"✅ 已配置 Stagehand 使用硅基流动 API")
            logger.debug(f"   API 地址: {self.api_base_url}")
            logger.debug(f"   模型: {self.model_name}")
            logger.debug(f"   API Key: {self.model_api_key[:10]}...{self.model_api_key[-4:]}")
        else:
            logger.warning("⚠️  未设置硅基流动 API Key，Stagehand 可能无法正常工作")
    
    async def start(self):
        """启动浏览器"""
        try:
            logger.info(f"启动 Stagehand (env={self.env})...")
            
            # 初始化 Stagehand
            # 注意：Stagehand 使用 litellm，会读取 OPENAI_API_BASE 和 OPENAI_API_KEY 环境变量
            stagehand_kwargs = {
                "env": self.env,
            }
            
            # 如果有 API Key，传递给 Stagehand
            if self.model_api_key:
                stagehand_kwargs["model_api_key"] = self.model_api_key
                # 如果支持 model 参数，设置模型名称
                # Stagehand 可能支持 model 参数来指定使用的模型
                if hasattr(Stagehand, '__init__') and 'model' in Stagehand.__init__.__annotations__:
                    stagehand_kwargs["model"] = self.model_name
            
            # 如果是本地模式，可以设置 headless
            if self.env == "LOCAL" and hasattr(Stagehand, 'headless'):
                stagehand_kwargs["headless"] = self.headless
            
            logger.debug(f"Stagehand 初始化参数: env={self.env}, API_BASE={self.api_base_url}")
            
            self.stagehand = Stagehand(**stagehand_kwargs)
            await self.stagehand.init()
            
            # 获取 page 对象
            self.page = self.stagehand.page
            
            logger.info("Stagehand 启动成功")
            
            # 如果有 Browserbase session ID，打印链接
            if hasattr(self.stagehand, 'browserbaseSessionID') and self.stagehand.browserbaseSessionID:
                logger.info(f"Browserbase Session: https://browserbase.com/sessions/{self.stagehand.browserbaseSessionID}")
                
        except Exception as e:
            logger.error(f"启动 Stagehand 失败: {e}")
            raise
    
    async def navigate(self, url: str, wait_until: str = "networkidle"):
        """
        导航到指定 URL
        
        Args:
            url: 目标 URL
            wait_until: 等待条件（Stagehand 会自动处理）
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start()")
        
        try:
            logger.info(f"导航到: {url}")
            await self.page.goto(url)
            await asyncio.sleep(1)  # 等待页面稳定
        except Exception as e:
            logger.error(f"导航失败: {e}")
            raise
    
    async def act(self, instruction: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Stagehand 的 act() 方法：使用自然语言执行操作
        
        Args:
            instruction: 自然语言指令
            timeout: 超时时间（Stagehand 内部处理）
            
        Returns:
            操作结果
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start()")
        
        try:
            logger.info(f"执行操作: {instruction}")
            result = await self.page.act(instruction)
            logger.debug(f"操作完成: {result}")
            return result
        except Exception as e:
            logger.error(f"执行操作失败: {e}")
            await self.screenshot(f"act_error_{int(asyncio.get_event_loop().time())}.png")
            raise
    
    async def extract(
        self,
        instruction: str,
        schema: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        Stagehand 的 extract() 方法：使用自然语言提取结构化数据
        
        Args:
            instruction: 提取指令
            schema: 可选的数据模式（字典格式，如 {"title": {"type": "string"}}）
            
        Returns:
            提取的数据
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            logger.info(f"提取数据: {instruction}")
            
            extract_kwargs = {
                "instruction": instruction
            }
            
            # 如果有 schema，添加到参数中
            if schema:
                extract_kwargs["schema"] = schema
            
            result = await self.page.extract(**extract_kwargs)
            logger.debug(f"提取完成: {result}")
            return result
        except Exception as e:
            logger.error(f"提取数据失败: {e}")
            raise
    
    async def observe(self, instruction: str) -> List[Dict[str, Any]]:
        """
        Stagehand 的 observe() 方法：发现页面上的可用操作
        
        Args:
            instruction: 观察指令
            
        Returns:
            发现的元素列表
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            logger.info(f"观察页面: {instruction}")
            result = await self.page.observe(instruction)
            logger.debug(f"观察完成: {len(result) if isinstance(result, list) else 'N/A'} 个元素")
            return result
        except Exception as e:
            logger.error(f"观察页面失败: {e}")
            return []
    
    # 兼容性方法：为了与现有代码兼容
    async def click(self, selector: str, timeout: Optional[int] = None):
        """兼容性方法：使用 act 执行点击"""
        return await self.act(f"点击 {selector}")
    
    async def fill(self, selector: str, text: str, timeout: Optional[int] = None):
        """兼容性方法：使用 act 执行填写"""
        return await self.act(f"在 {selector} 中输入 '{text}'")
    
    async def wait_for_selector(
        self,
        selector: str,
        timeout: Optional[int] = None,
        state: str = "visible"
    ):
        """兼容性方法：使用 act 等待元素"""
        return await self.act(f"等待 {selector} 出现")
    
    async def get_text(self, selector: str) -> str:
        """兼容性方法：使用 extract 获取文本"""
        result = await self.extract(
            f"提取 {selector} 的文本内容",
            schema={"text": {"type": "string"}}
        )
        return result.get("text", "") if isinstance(result, dict) else str(result)
    
    async def screenshot(self, filename: Optional[str] = None, full_page: bool = False):
        """
        截图
        
        Args:
            filename: 文件名
            full_page: 是否截取整页
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        if not filename:
            import time
            filename = f"screenshot_{int(time.time())}.png"
        
        filepath = self.screenshots_dir / filename
        
        try:
            # 使用 Stagehand page 的截图方法
            if hasattr(self.page, 'screenshot'):
                await self.page.screenshot(path=str(filepath), full_page=full_page)
            elif hasattr(self.page, 'screenshot_path'):
                # 备用方法
                await self.page.screenshot_path(str(filepath))
            else:
                logger.warning("Stagehand page 不支持截图，跳过")
                return None
            
            logger.info(f"截图已保存: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return None
    
    async def close(self):
        """关闭浏览器"""
        try:
            if self.stagehand:
                await self.stagehand.close()
            logger.info("浏览器已关闭")
        except Exception as e:
            logger.error(f"关闭浏览器失败: {e}")
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

