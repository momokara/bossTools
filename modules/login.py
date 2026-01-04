"""Boss直聘登录模块"""
import asyncio
from typing import Optional
from loguru import logger
from agents import BrowserAgent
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
        self.user_login_url = f"{self.base_url}/web/user/?ka=header-login"  # 用户登录页面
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
            
            # 使用官方 Stagehand 的自然语言操作
            if use_natural_language:
                try:
                    logger.info("使用 Stagehand 自然语言方式登录...")
                    # 使用官方 Stagehand 的 act() 方法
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
            await asyncio.sleep(1)
            
            # 获取当前页面 URL
            current_url = ""
            page = None
            if hasattr(self.browser, 'page') and self.browser.page:
                try:
                    page = self.browser.page
                    current_url = page.url
                except:
                    pass
            
            # 检查是否在登录页面（排除用户中心页面）
            if current_url and "/web/user/" in current_url and "?ka=header-login" in current_url:
                # 这是登录页面，检查是否有登录表单
                try:
                    if page:
                        # 检查是否有"立即登录"按钮或登录表单
                        page_content = await page.content()
                        if "立即登录" in page_content or "登录" in page_content:
                            # 检查是否有二维码元素
                            qr_elements = [
                                ".qrcode",
                                ".qr-code",
                                "#qrCode",
                                "[class*='qrcode']",
                                "[class*='qr-code']"
                            ]
                            for qr_selector in qr_elements:
                                try:
                                    if await page.query_selector(qr_selector):
                                        logger.debug("检测到二维码登录页面")
                                        return False
                                except:
                                    continue
                except:
                    pass
            
            # 如果 URL 中包含 login，可能未登录（但要排除用户中心）
            if current_url and "login" in current_url.lower() and "/web/user/" not in current_url:
                return False
            
            # 检查登录后的特征元素
            logged_in_indicators = [
                ".user-info",
                ".header-user",
                ".user-name",
                "a[href*='/web/geek/user']",
                ".nav-user",
                "[data-testid='user-info']"
            ]
            
            for selector in logged_in_indicators:
                try:
                    if hasattr(self.browser, 'wait_for_selector'):
                        await self.browser.wait_for_selector(selector, timeout=2000)
                        logger.debug(f"找到登录标识: {selector}")
                        return True
                except:
                    continue
            
            # 尝试使用 extract 方法检查是否有用户信息
            try:
                if hasattr(self.browser, 'extract'):
                    result = await self.browser.extract(
                        "检查页面上是否有用户头像、用户名或'我的'等登录后的元素",
                        schema={"has_user_info": {"type": "boolean"}}
                    )
                    if isinstance(result, dict) and result.get("has_user_info"):
                        return True
            except:
                pass
            
            # 检查 URL：如果不在登录页面，可能已登录
            if current_url and "login" not in current_url.lower():
                # 进一步检查：如果页面有用户相关链接，认为已登录
                try:
                    page_content = ""
                    if hasattr(self.browser, 'page') and self.browser.page:
                        page_content = await self.browser.page.content()
                    if page_content and ("我的" in page_content or "user" in page_content.lower()):
                        logger.debug(f"从页面内容判断已登录: {current_url}")
                        return True
                except:
                    pass
            
            return False
        except Exception as e:
            logger.error(f"检查登录状态失败: {e}")
            return False
    
    async def ensure_logged_in(self, timeout: Optional[int] = None) -> bool:
        """
        确保已登录，如果未登录则跳转到登录页面并等待用户手动登录
        
        Args:
            timeout: 等待登录的超时时间（秒），默认使用配置中的值（300秒）
            
        Returns:
            是否登录成功
        """
        try:
            logger.info("检查登录状态...")
            
            # 先检查当前是否已登录
            if await self._check_login_status():
                logger.info("✅ 已登录，无需重新登录")
                return True
            
            logger.warning("⚠️  检测到未登录状态")
            logger.info(f"正在跳转到登录页面: {self.user_login_url}")
            
            # 跳转到用户登录页面
            await self.browser.navigate(self.user_login_url)
            await asyncio.sleep(3)  # 等待页面加载，包括可能的二维码
            
            # 检查是否出现二维码
            try:
                if hasattr(self.browser, 'page') and self.browser.page:
                    page = self.browser.page
                    # 检查二维码相关元素
                    qr_selectors = [
                        ".qrcode",
                        ".qr-code",
                        "#qrCode",
                        "[class*='qrcode']",
                        "[class*='qr-code']",
                        ".login-qrcode"
                    ]
                    has_qrcode = False
                    for selector in qr_selectors:
                        try:
                            element = await page.query_selector(selector)
                            if element:
                                has_qrcode = True
                                logger.info("📱 检测到二维码登录界面")
                                break
                        except:
                            continue
                    
                    if has_qrcode:
                        logger.info("=" * 60)
                        logger.info("📱 二维码登录提示")
                        logger.info("")
                        logger.info("检测到二维码登录方式，您可以：")
                        logger.info("   1. 使用手机 Boss直聘 APP 扫描二维码登录")
                        logger.info("   2. 或者点击切换到密码登录（如果有此选项）")
                        logger.info("   3. 完成登录后程序将自动检测")
                        logger.info("=" * 60)
            except Exception as e:
                logger.debug(f"检查二维码时出错: {e}")
            
            # 等待用户手动登录
            # 使用配置的超时时间，如果没有传入则使用默认值
            wait_timeout = timeout if timeout is not None else settings.login_wait_timeout
            
            logger.info("=" * 60)
            logger.info("⏳ 等待用户手动登录...")
            logger.info("")
            logger.info("请在浏览器中完成登录操作：")
            logger.info(f"   1. 查看已打开的浏览器窗口")
            logger.info(f"   2. 在登录页面输入用户名和密码")
            logger.info(f"   3. 完成验证码（如有）")
            logger.info(f"   4. 等待登录成功")
            logger.info("")
            logger.info(f"⏱️  最多等待 {wait_timeout} 秒 ({wait_timeout // 60} 分钟)")
            logger.info("=" * 60)
            
            import time
            start_time = time.time()
            check_interval = 3  # 每 3 秒检查一次
            
            while time.time() - start_time < wait_timeout:
                # 检查是否已登录
                if await self._check_login_status():
                    logger.info("✅ 登录成功！")
                    await asyncio.sleep(1)  # 等待页面完全加载
                    return True
                
                # 显示剩余时间
                remaining = int(wait_timeout - (time.time() - start_time))
                if remaining > 0 and remaining % 30 == 0:  # 每 30 秒提示一次
                    logger.info(f"⏳ 仍在等待登录... (剩余 {remaining} 秒)")
                
                await asyncio.sleep(check_interval)
            
            # 超时
            logger.error(f"❌ 等待登录超时（{wait_timeout} 秒）")
            logger.error("请手动完成登录后重新运行程序，或增加超时时间")
            return False
            
        except Exception as e:
            logger.error(f"确保登录状态失败: {e}")
            await self.browser.screenshot("ensure_login_error.png")
            return False

