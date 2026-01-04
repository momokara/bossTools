"""浏览器自动化 Agent - 集成 Stagehand 风格的自然语言操作"""
import asyncio
import json
from pathlib import Path
from typing import Optional, Dict, Any, List, TypeVar, Type
from loguru import logger
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from config.settings import settings

T = TypeVar('T')


class BrowserAgent:
    """基于 Stagehand/Playwright 的浏览器自动化 Agent
    
    提供 Stagehand 风格的自然语言操作接口：
    - act(): 使用自然语言执行操作
    - extract(): 使用自然语言提取结构化数据
    - observe(): 发现页面上的可用操作
    """
    
    def __init__(self, headless: Optional[bool] = None, llm_agent=None):
        """
        初始化浏览器 Agent
        
        Args:
            headless: 是否使用无头模式，默认使用配置中的值
            llm_agent: LLM Agent 实例，用于处理自然语言指令
        """
        self.headless = headless if headless is not None else settings.browser_headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.llm_agent = llm_agent
        self.screenshots_dir = Path("screenshots")
        self.screenshots_dir.mkdir(exist_ok=True)
    
    async def start(self):
        """启动浏览器"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled"]
            )
            self.context = await self.browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
            )
            self.page = await self.context.new_page()
            logger.info("浏览器启动成功")
        except Exception as e:
            logger.error(f"启动浏览器失败: {e}")
            raise
    
    async def navigate(self, url: str, wait_until: str = "networkidle"):
        """
        导航到指定 URL
        
        Args:
            url: 目标 URL
            wait_until: 等待条件，默认为 networkidle
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start()")
        
        try:
            logger.info(f"导航到: {url}")
            await self.page.goto(url, wait_until=wait_until, timeout=settings.browser_timeout)
            await asyncio.sleep(1)  # 等待页面稳定
        except Exception as e:
            logger.error(f"导航失败: {e}")
            raise
    
    async def click(self, selector: str, timeout: Optional[int] = None):
        """
        点击元素
        
        Args:
            selector: CSS 选择器或文本内容
            timeout: 超时时间（毫秒）
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        timeout = timeout or settings.browser_timeout
        try:
            await self.page.click(selector, timeout=timeout)
            logger.debug(f"点击元素: {selector}")
        except Exception as e:
            logger.error(f"点击元素失败 {selector}: {e}")
            raise
    
    async def fill(self, selector: str, text: str, timeout: Optional[int] = None):
        """
        填写输入框
        
        Args:
            selector: CSS 选择器
            text: 要填写的文本
            timeout: 超时时间（毫秒）
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        timeout = timeout or settings.browser_timeout
        try:
            await self.page.fill(selector, text, timeout=timeout)
            logger.debug(f"填写输入框 {selector}: {text[:20]}...")
        except Exception as e:
            logger.error(f"填写输入框失败 {selector}: {e}")
            raise
    
    async def wait_for_selector(
        self,
        selector: str,
        timeout: Optional[int] = None,
        state: str = "visible"
    ):
        """
        等待元素出现
        
        Args:
            selector: CSS 选择器
            timeout: 超时时间（毫秒）
            state: 等待状态（visible, hidden, attached, detached）
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        timeout = timeout or settings.browser_timeout
        try:
            await self.page.wait_for_selector(selector, timeout=timeout, state=state)
            logger.debug(f"元素已出现: {selector}")
        except Exception as e:
            logger.error(f"等待元素超时 {selector}: {e}")
            raise
    
    async def get_text(self, selector: str) -> str:
        """
        获取元素文本内容
        
        Args:
            selector: CSS 选择器
            
        Returns:
            元素的文本内容
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            text = await self.page.text_content(selector)
            return text.strip() if text else ""
        except Exception as e:
            logger.error(f"获取文本失败 {selector}: {e}")
            return ""
    
    async def get_all_text(self, selector: str) -> list[str]:
        """
        获取所有匹配元素的文本内容
        
        Args:
            selector: CSS 选择器
            
        Returns:
            元素文本列表
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            elements = await self.page.query_selector_all(selector)
            texts = []
            for element in elements:
                text = await element.text_content()
                if text:
                    texts.append(text.strip())
            return texts
        except Exception as e:
            logger.error(f"获取文本列表失败 {selector}: {e}")
            return []
    
    async def get_attribute(self, selector: str, attribute: str) -> Optional[str]:
        """
        获取元素属性值
        
        Args:
            selector: CSS 选择器
            attribute: 属性名
            
        Returns:
            属性值
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            element = await self.page.query_selector(selector)
            if element:
                return await element.get_attribute(attribute)
            return None
        except Exception as e:
            logger.error(f"获取属性失败 {selector}.{attribute}: {e}")
            return None
    
    async def screenshot(self, filename: Optional[str] = None, full_page: bool = False):
        """
        截图
        
        Args:
            filename: 文件名，默认为时间戳
            full_page: 是否截取整页
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        if not filename:
            import time
            filename = f"screenshot_{int(time.time())}.png"
        
        filepath = self.screenshots_dir / filename
        await self.page.screenshot(path=str(filepath), full_page=full_page)
        logger.info(f"截图已保存: {filepath}")
        return filepath
    
    async def evaluate(self, script: str) -> Any:
        """
        执行 JavaScript 代码
        
        Args:
            script: JavaScript 代码
            
        Returns:
            执行结果
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            return await self.page.evaluate(script)
        except Exception as e:
            logger.error(f"执行 JavaScript 失败: {e}")
            raise
    
    async def wait(self, timeout: int):
        """
        等待指定时间
        
        Args:
            timeout: 等待时间（毫秒）
        """
        await asyncio.sleep(timeout / 1000.0)
    
    async def close(self):
        """关闭浏览器"""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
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
    
    async def act(self, instruction: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Stagehand 风格的 act() 方法：使用自然语言执行操作
        
        例如：
            await browser.act("点击登录按钮")
            await browser.act("在用户名输入框中输入 'admin'")
            await browser.act("滚动到页面底部")
        
        Args:
            instruction: 自然语言指令
            timeout: 超时时间（毫秒）
            
        Returns:
            操作结果字典
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start()")
        
        if not self.llm_agent:
            raise RuntimeError("LLM Agent 未设置，无法使用自然语言操作")
        
        try:
            logger.info(f"执行自然语言操作: {instruction}")
            
            # 获取页面上下文
            page_html = await self.page.content()
            page_title = await self.page.title()
            current_url = self.page.url
            
            # 使用 LLM 将自然语言指令转换为具体的操作步骤
            system_prompt = """你是一个浏览器自动化助手，负责将自然语言指令转换为具体的浏览器操作步骤。

用户会给你一个自然语言指令和当前页面的上下文信息，你需要：
1. 理解指令意图
2. 识别需要操作的元素（通过 CSS 选择器、文本内容、位置等）
3. 确定操作类型（点击、输入、滚动、等待等）
4. 返回 JSON 格式的操作步骤

返回格式：
{
    "actions": [
        {
            "type": "click|fill|scroll|wait|navigate",
            "selector": "CSS 选择器或文本描述",
            "value": "操作值（如输入文本、滚动距离等）",
            "description": "操作描述"
        }
    ]
}"""
            
            user_prompt = f"""页面标题: {page_title}
当前URL: {current_url}

请执行以下操作：
{instruction}

页面关键HTML片段（前5000字符）：
{page_html[:5000]}

请返回具体的操作步骤。"""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await self.llm_agent.chat(messages, temperature=0.3)
            
            # 解析操作步骤
            actions = self._parse_actions(response)
            
            # 执行操作
            results = []
            for action in actions:
                try:
                    result = await self._execute_action(action, timeout)
                    results.append(result)
                except Exception as e:
                    logger.error(f"执行操作失败: {action}, 错误: {e}")
                    results.append({"success": False, "error": str(e)})
            
            return {
                "success": all(r.get("success", False) for r in results),
                "instruction": instruction,
                "actions": results
            }
            
        except Exception as e:
            logger.error(f"执行自然语言操作失败: {e}")
            await self.screenshot(f"act_error_{int(asyncio.get_event_loop().time())}.png")
            raise
    
    async def extract(
        self,
        instruction: str,
        schema: Optional[Type] = None
    ) -> Any:
        """
        Stagehand 风格的 extract() 方法：使用自然语言提取结构化数据
        
        例如：
            data = await browser.extract("提取所有简历的姓名和联系方式")
            price = await browser.extract("提取商品价格", schema=float)
        
        Args:
            instruction: 提取指令
            schema: 可选的数据模式/类型提示
            
        Returns:
            提取的数据
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        if not self.llm_agent:
            raise RuntimeError("LLM Agent 未设置，无法使用自然语言提取")
        
        try:
            logger.info(f"提取数据: {instruction}")
            
            # 获取页面内容
            page_html = await self.page.content()
            
            # 使用 LLM 提取数据
            extraction_instructions = instruction
            if schema:
                extraction_instructions += f"\n数据类型: {schema.__name__}"
            
            result = await self.llm_agent.extract_page_data(
                page_html,
                extraction_instructions
            )
            
            return result
            
        except Exception as e:
            logger.error(f"提取数据失败: {e}")
            raise
    
    async def observe(self, instruction: str) -> List[Dict[str, str]]:
        """
        Stagehand 风格的 observe() 方法：发现页面上的可用操作
        
        例如：
            actions = await browser.observe("查找所有可点击的按钮")
            links = await browser.observe("发现所有导航链接")
        
        Args:
            instruction: 观察指令
            
        Returns:
            发现的元素列表，每个元素包含描述和选择器
        """
        if not self.page:
            raise RuntimeError("浏览器未启动")
        
        try:
            logger.info(f"观察页面: {instruction}")
            
            # 获取页面关键信息
            page_html = await self.page.content()
            
            if self.llm_agent:
                # 使用 LLM 分析页面
                extraction_instructions = f"""根据以下观察指令，从页面中找出相关元素：

{instruction}

请返回找到的所有元素的列表，每个元素包含：
- description: 元素描述
- selector: CSS 选择器
- text: 元素文本内容
- type: 元素类型（button, link, input等）

返回 JSON 数组格式。"""
                
                result = await self.llm_agent.extract_page_data(
                    page_html[:10000],
                    extraction_instructions
                )
                
                if isinstance(result, list):
                    return result
                elif isinstance(result, dict) and "elements" in result:
                    return result["elements"]
            
            # 备用方案：使用基本的元素查找
            return await self._basic_observe(instruction)
            
        except Exception as e:
            logger.error(f"观察页面失败: {e}")
            return []
    
    def _parse_actions(self, llm_response: str) -> List[Dict[str, Any]]:
        """解析 LLM 返回的操作步骤"""
        try:
            # 尝试提取 JSON
            json_str = self._extract_json_from_text(llm_response)
            data = json.loads(json_str)
            
            if "actions" in data:
                return data["actions"]
            elif isinstance(data, list):
                return data
            else:
                return [data]
        except Exception as e:
            logger.warning(f"解析操作步骤失败: {e}, 使用备用方案")
            # 简单解析：尝试识别常见操作
            return [{"type": "click", "selector": "", "description": llm_response}]
    
    def _extract_json_from_text(self, text: str) -> str:
        """从文本中提取 JSON 字符串"""
        start = text.find("{")
        end = text.rfind("}") + 1
        
        if start != -1 and end > start:
            return text[start:end]
        
        # 尝试代码块
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            return text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            return text[start:end].strip()
        
        return text.strip()
    
    async def _execute_action(self, action: Dict[str, Any], timeout: Optional[int] = None) -> Dict[str, Any]:
        """执行单个操作"""
        action_type = action.get("type", "").lower()
        selector = action.get("selector", "")
        value = action.get("value", "")
        description = action.get("description", "")
        
        timeout = timeout or settings.browser_timeout
        
        try:
            if action_type == "click":
                # 尝试多种选择器方式
                if selector:
                    await self.click(selector, timeout)
                elif value:  # 可能是指文本内容
                    await self.page.click(f"text={value}", timeout=timeout)
                else:
                    raise ValueError("缺少选择器")
                return {"success": True, "action": "click", "selector": selector}
            
            elif action_type == "fill" or action_type == "type":
                if not selector:
                    raise ValueError("填写操作需要选择器")
                await self.fill(selector, str(value), timeout)
                return {"success": True, "action": "fill", "selector": selector}
            
            elif action_type == "scroll":
                if value:
                    # 滚动到指定位置
                    await self.page.evaluate(f"window.scrollBy(0, {value})")
                else:
                    # 滚动到底部
                    await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                return {"success": True, "action": "scroll"}
            
            elif action_type == "wait":
                wait_time = int(value) if value else 1000
                await asyncio.sleep(wait_time / 1000.0)
                return {"success": True, "action": "wait"}
            
            elif action_type == "navigate":
                if value:
                    await self.navigate(value)
                return {"success": True, "action": "navigate", "url": value}
            
            else:
                logger.warning(f"未知的操作类型: {action_type}")
                return {"success": False, "error": f"未知操作类型: {action_type}"}
                
        except Exception as e:
            logger.error(f"执行操作失败 {action_type}: {e}")
            return {"success": False, "action": action_type, "error": str(e)}
    
    async def _basic_observe(self, instruction: str) -> List[Dict[str, str]]:
        """基础的页面观察（不使用 LLM）"""
        elements = []
        
        try:
            # 根据指令查找元素
            if "按钮" in instruction or "button" in instruction.lower():
                buttons = await self.page.query_selector_all("button, [role='button'], .btn, .button")
                for btn in buttons[:10]:  # 限制数量
                    text = await btn.text_content()
                    if text:
                        elements.append({
                            "description": f"按钮: {text.strip()}",
                            "type": "button",
                            "text": text.strip()
                        })
            
            if "链接" in instruction or "link" in instruction.lower():
                links = await self.page.query_selector_all("a")
                for link in links[:10]:
                    text = await link.text_content()
                    href = await link.get_attribute("href")
                    if text:
                        elements.append({
                            "description": f"链接: {text.strip()}",
                            "type": "link",
                            "text": text.strip(),
                            "href": href or ""
                        })
            
            return elements
        except Exception as e:
            logger.error(f"基础观察失败: {e}")
            return []

