"""Boss直聘登录模块"""
import asyncio
from typing import Optional
from loguru import logger
from agents.browser_agent import BrowserAgent
from config.settings import settings


class BossLogin:
    """Boss直聘自动登录"""
    
    def __init__(self, browser_agent: BrowserAgent):
        """
        初始化登录模块
        
        Args:
            browser_agent: 浏览器 Agent 实例
        """
        self.browser = browser_agent
        self.base_url = settings.boss_base_url
        self.login_url = f"{self.base_url}/web/geek/login"
        self.username = settings.boss_username
        self.password = settings.boss_password
    
    async def login(self, use_natural_language: bool = True) -> bool:
        """
        执行登录
        
        Args:
            use_natural_language: 是否使用自然语言操作（Stagehand 风格）
        
        Returns:
            是否登录成功
        """
        try:
            logger.info("开始登录 Boss直聘...")
            
            # 导航到登录页面
            await self.browser.navigate(self.login_url)
            await asyncio.sleep(2)
            
            # 如果支持自然语言操作，优先使用
            if use_natural_language and self.browser.llm_agent:
                try:
                    logger.info("使用自然语言方式登录...")
                    # 使用 Stagehand 风格的 act() 方法
                    await self.browser.act(f"在用户名输入框中输入 '{self.username}'")
                    await asyncio.sleep(0.5)
                    await self.browser.act(f"在密码输入框中输入 '{self.password}'")
                    await asyncio.sleep(0.5)
                    await self.browser.act("点击登录按钮")
                    await asyncio.sleep(3)
                except Exception as e:
                    logger.warning(f"自然语言登录失败，切换到传统方式: {e}")
                    use_natural_language = False
            
            # 传统方式登录（备用方案）
            if not use_natural_language:
                # 等待登录表单加载
                await self.browser.wait_for_selector("input[name='phone']", timeout=10000)
                
                # 输入用户名
                username_selector = "input[name='phone']"
                await self.browser.fill(username_selector, self.username)
                await asyncio.sleep(0.5)
                
                # 输入密码
                password_selector = "input[name='password'], input[type='password']"
                await self.browser.fill(password_selector, self.password)
                await asyncio.sleep(0.5)
                
                # 点击登录按钮
                login_button_selector = "button[type='submit'], .btn-login, button:has-text('登录')"
                await self.browser.click(login_button_selector)
                
                # 等待登录完成（可能跳转到首页或出现验证码）
                await asyncio.sleep(3)
            
            # 检查是否需要处理验证码
            if await self._check_verification_code():
                logger.warning("检测到验证码，需要人工处理")
                # 等待用户手动处理验证码
                await self._wait_for_manual_verification()
            
            # 检查登录状态
            if await self._check_login_status():
                logger.info("登录成功")
                return True
            else:
                logger.error("登录失败，请检查用户名和密码")
                return False
                
        except Exception as e:
            logger.error(f"登录过程出错: {e}")
            await self.browser.screenshot("login_error.png")
            raise
    
    async def _check_verification_code(self) -> bool:
        """
        检查是否需要验证码
        
        Returns:
            是否需要验证码
        """
        try:
            # 检查常见的验证码元素
            captcha_selectors = [
                ".geetest_holder",
                ".captcha",
                "#captcha",
                ".slider-verify",
                "iframe[src*='captcha']"
            ]
            
            for selector in captcha_selectors:
                try:
                    await self.browser.wait_for_selector(selector, timeout=2000)
                    return True
                except:
                    continue
            
            return False
        except:
            return False
    
    async def _wait_for_manual_verification(self, timeout: int = 120):
        """
        等待用户手动处理验证码
        
        Args:
            timeout: 超时时间（秒）
        """
        logger.info(f"等待 {timeout} 秒让用户手动处理验证码...")
        logger.info("请在新打开的浏览器窗口中完成验证码验证")
        
        import time
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if await self._check_login_status():
                logger.info("验证码已处理，登录成功")
                return
            await asyncio.sleep(2)
        
        logger.warning("等待验证码超时")
    
    async def _check_login_status(self) -> bool:
        """
        检查是否已登录
        
        Returns:
            是否已登录
        """
        try:
            # 等待页面加载
            await asyncio.sleep(2)
            
            # 检查登录后的特征元素
            logged_in_indicators = [
                ".user-info",
                ".header-user",
                "a[href*='user']",
                ".nav-user"
            ]
            
            for selector in logged_in_indicators:
                try:
                    await self.browser.wait_for_selector(selector, timeout=3000)
                    logger.debug(f"找到登录标识: {selector}")
                    return True
                except:
                    continue
            
            # 检查 URL 是否跳转到首页或其他已登录页面
            current_url = await self.browser.page.url if self.browser.page else ""
            if "login" not in current_url.lower():
                logger.debug(f"URL 已跳转: {current_url}")
                return True
            
            return False
        except Exception as e:
            logger.error(f"检查登录状态失败: {e}")
            return False

