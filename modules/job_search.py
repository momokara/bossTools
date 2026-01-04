"""岗位检索模块"""
import asyncio
import re
import base64
from typing import List, Dict, Any, Optional
from loguru import logger
from agents import BrowserAgent
from agents.llm_agent import LLMAgent
from utils.nlp_parser import SearchParams
from config.settings import settings


class JobSearch:
    """岗位检索模块"""
    
    def __init__(self, browser_agent: BrowserAgent, llm_agent: LLMAgent):
        """
        初始化岗位检索模块
        
        Args:
            browser_agent: 浏览器 Agent 实例
            llm_agent: LLM Agent 实例
        """
        self.browser = browser_agent
        self.llm = llm_agent
        self.base_url = settings.boss_base_url
        self.job_search_url = f"{self.base_url}/web/geek/job"
        # 添加缓存数组，用于累积所有页面的岗位数据
        self.all_jobs_cache: List[Dict[str, Any]] = []
    
    @staticmethod
    def _is_valid_salary_text(text: str) -> bool:
        """
        检查薪资文本是否有效（不是字体图标编码的乱码）
        
        Args:
            text: 薪资文本
            
        Returns:
            True如果文本有效，False如果是乱码
        """
        if not text:
            return False
        
        import re
        # 如果包含正常数字和K/万等字符，认为是有效文本
        if re.search(r'[\dKk万]', text):
            # 检查是否包含明显的乱码字符（私有使用区字符或特殊Unicode）
            # 字体图标通常使用私有使用区的字符（U+E000-U+F8FF）
            if re.search(r'[\uE000-\uF8FF]', text):
                return False
            return True
        
        return False
    
    @staticmethod
    def _decode_salary_text(text: str) -> str:
        """
        解码薪资文本：处理字体图标编码的薪资显示
        
        Boss直聘等网站可能使用字体图标来显示数字，导致textContent提取到的是Unicode字符
        这里尝试将这些字符转换为正常数字
        
        Args:
            text: 原始薪资文本
            
        Returns:
            解码后的薪资文本
        """
        if not text:
            return ""
        
        import re
        # 如果文本看起来像是正常的薪资格式（包含数字和常见字符），直接返回
        if re.search(r'[\dKk万]', text):
            # 清理文本，保留数字、K、k、万、-、~、.、/、以上、以下等
            cleaned = re.sub(r'[^\dKk万\-~\./以上以下]', ' ', text)
            # 去除多余空格
            cleaned = re.sub(r'\s+', '', cleaned)
            return cleaned if cleaned else text
        
        # 如果文本是乱码（字体图标Unicode字符），尝试通过字符编码范围识别
        # 但这种方法不够可靠，最好在JavaScript层就使用innerText提取
        
        # 暂时返回原文本，让前端或用户看到问题
        return text.strip()
    
    @staticmethod
    def _beautify_text(text: str) -> str:
        """
        美化文本：去除HTML标签、样式、多余空白、网站名称等
        
        Args:
            text: 原始文本
            
        Returns:
            美化后的文本
        """
        if not text:
            return ""
        
        # 去除HTML标签（包括style和script标签及其内容）
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<[^>]+>', '', text)  # 去除所有HTML标签
        
        # 解码HTML实体
        import html
        text = html.unescape(text)
        
        # 移除网站相关文本（BOSS直聘、boss直聘、直聘等）
        website_patterns = [
            r'BOSS直聘',
            r'boss直聘',
            r'Boss直聘',
            r'BOSS直聘网',
            r'直聘',
            r'zhipin\.com',
            r'www\.zhipin\.com',
            r'智联招聘',
            r'前程无忧',
            r'拉勾网',
            r'猎聘',
            r'脉脉',
            r'领英',
            r'LinkedIn',
        ]
        for pattern in website_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # 去除多余的空白字符
        # 将多个连续空白字符（包括空格、制表符、换行符）替换为单个空格
        text = re.sub(r'\s+', ' ', text)
        
        # 去除首尾空白
        text = text.strip()
        
        # 去除常见的无意义字符和符号
        # 去除过多的连续标点符号
        text = re.sub(r'[。，、；：]{3,}', '。', text)
        
        # 去除行首行尾的特殊字符
        text = re.sub(r'^[^\w\u4e00-\u9fa5]+', '', text)
        text = re.sub(r'[^\w\u4e00-\u9fa5]+$', '', text)
        
        # 限制最大长度（避免过长）
        if len(text) > 5000:
            text = text[:5000] + "..."
        
        return text
    
    async def search(self, params: SearchParams, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        搜索岗位
        
        Args:
            params: 搜索参数
            max_results: 最大结果数量，默认使用配置中的值
            
        Returns:
            岗位列表
        """
        max_results = max_results or settings.max_search_results
        
        # 重置缓存数组
        self.all_jobs_cache = []
        
        try:
            logger.info(f"开始搜索岗位: {params.keywords}")
            
            # 导航到岗位搜索页面
            await self.browser.navigate(self.job_search_url)
            await asyncio.sleep(2)
            
            # 输入搜索关键词
            await self._enter_search_keywords(params)
            
            # 应用筛选条件
            await self._apply_filters(params)
            
            # 等待搜索结果加载
            await asyncio.sleep(2)
            
            # 提取搜索结果
            jobs = []
            page = 1
            max_pages = (max_results // 30) + 2  # 每页最多30个，增加一些页数
            
            while len(jobs) < max_results and page <= max_pages:
                logger.info(f"正在提取第 {page} 页岗位...")
                
                # 提取当前页的岗位
                page_jobs = await self._extract_page_jobs()
                if page_jobs:
                    jobs.extend(page_jobs)
                    # 更新缓存数组
                    self.all_jobs_cache.extend(page_jobs)
                    logger.info(f"当前累计提取 {len(self.all_jobs_cache)} 个岗位")
                
                if len(jobs) >= max_results:
                    jobs = jobs[:max_results]
                    self.all_jobs_cache = jobs[:max_results]
                    break
                
                # 尝试翻页
                if not await self._go_to_next_page():
                    logger.info("已到达最后一页")
                    break
                
                page += 1
                # 翻页后等待页面稳定
                await asyncio.sleep(3)
            
            logger.info(f"共找到 {len(jobs)} 个岗位")
            return jobs
            
        except Exception as e:
            logger.error(f"搜索岗位失败: {e}")
            await self.browser.screenshot("job_search_error.png")
            raise
    
    async def _enter_search_keywords(self, params: SearchParams):
        """输入搜索关键词（优先使用 Playwright 直接操作）"""
        try:
            # 获取搜索关键词（优先使用 keywords，其次使用 position）
            search_keyword = params.keywords or params.position or ""
            if not search_keyword:
                logger.warning("未提供搜索关键词")
                return
            
            logger.info(f"输入搜索关键词: {search_keyword}")
            
            # 获取 page 对象
            page_obj = self.browser.page
            if not page_obj:
                raise RuntimeError("浏览器未启动")
            
            # 尝试访问底层的 Playwright page
            if hasattr(page_obj, '_page') or hasattr(page_obj, 'page'):
                page_obj = getattr(page_obj, '_page', None) or getattr(page_obj, 'page', None)
            
            # 查找搜索框（使用多个可能的选择器）
            search_selectors = [
                "input[placeholder*='搜索职位']",
                "input[placeholder*='搜索']",
                "input[type='search']",
                ".search-input input",
                "#search-input",
                "input[name='query']",
                "input[name='keyword']",
                "input[class*='search']",
                "input[class*='keyword']"
            ]
            
            search_input = None
            for selector in search_selectors:
                try:
                    if hasattr(page_obj, 'query_selector'):
                        search_input = await page_obj.query_selector(selector)
                    elif hasattr(page_obj, 'locator'):
                        search_input = await page_obj.locator(selector).first
                        if await search_input.count() > 0:
                            search_input = await search_input.element_handle()
                        else:
                            search_input = None
                    
                    if search_input:
                        logger.debug(f"找到搜索框: {selector}")
                        break
                except Exception as e:
                    logger.debug(f"选择器 {selector} 查询失败: {e}")
                    continue
            
            if not search_input:
                logger.warning("未找到搜索框，尝试使用 URL 参数搜索")
                # 备用方案：直接构造搜索 URL
                from urllib.parse import quote
                encoded_keyword = quote(search_keyword)
                search_url = f"{self.job_search_url}?query={encoded_keyword}"
                await self.browser.navigate(search_url)
                await asyncio.sleep(2)
                return
            
            # 输入关键词（使用多种方式）
            try:
                # 方式1: 使用 Playwright 的 fill 方法
                if hasattr(search_input, 'fill'):
                    await search_input.fill("")  # 清空
                    await asyncio.sleep(0.2)
                    await search_input.fill(search_keyword)
                elif hasattr(search_input, 'type'):
                    await search_input.type(search_keyword)
                else:
                    # 方式2: 使用 JavaScript 设置值
                    await page_obj.evaluate(f"""
                    (el, value) => {{
                        if (el) {{
                            el.value = value;
                            el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                            el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                        }}
                    }}
                    """, search_input, search_keyword)
                
                await asyncio.sleep(0.5)
                logger.debug(f"已输入搜索关键词: {search_keyword}")
                
            except Exception as e:
                logger.warning(f"输入关键词失败: {e}，尝试使用 JavaScript")
                # 使用 JavaScript 直接设置
                await page_obj.evaluate(f"""
                () => {{
                    const inputs = document.querySelectorAll('input[placeholder*="搜索"], input[type="search"]');
                    for (const input of inputs) {{
                        input.value = '{search_keyword}';
                        input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                        input.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    }}
                }}
                """)
                await asyncio.sleep(0.5)
            
            # 点击搜索按钮或按回车
            search_button_selectors = [
                ".search-btn",
                "button[type='submit']",
                ".btn-search",
                "button.search",
                "[class*='search-btn']",
                "button:has-text('搜索')"
            ]
            
            clicked = False
            for btn_selector in search_button_selectors:
                try:
                    if hasattr(page_obj, 'query_selector'):
                        search_btn = await page_obj.query_selector(btn_selector)
                        if search_btn:
                            if hasattr(search_btn, 'click'):
                                await search_btn.click()
                            else:
                                await page_obj.evaluate("(el) => el.click()", search_btn)
                            clicked = True
                            logger.debug(f"点击搜索按钮: {btn_selector}")
                            break
                except Exception as e:
                    logger.debug(f"点击按钮 {btn_selector} 失败: {e}")
                    continue
            
            # 如果没找到按钮，尝试按回车
            if not clicked:
                try:
                    if hasattr(page_obj, 'keyboard'):
                        await page_obj.keyboard.press("Enter")
                        logger.debug("按回车键触发搜索")
                    elif hasattr(page_obj, 'press'):
                        await page_obj.press("input", "Enter")
                    else:
                        # 使用 JavaScript 触发回车
                        await page_obj.evaluate("""
                        () => {
                            const input = document.querySelector('input[placeholder*="搜索"], input[type="search"]');
                            if (input) {
                                const event = new KeyboardEvent('keydown', {
                                    key: 'Enter',
                                    code: 'Enter',
                                    keyCode: 13,
                                    bubbles: true
                                });
                                input.dispatchEvent(event);
                            }
                        }
                        """)
                except Exception as e:
                    logger.debug(f"按回车失败: {e}")
            
            # 等待搜索结果加载
            await asyncio.sleep(2)
            logger.info(f"✅ 搜索关键词 '{search_keyword}' 已提交")
            
        except Exception as e:
            logger.error(f"输入搜索关键词失败: {e}")
            # 最后备用方案：使用 URL 参数
            try:
                from urllib.parse import quote
                search_keyword = params.keywords or params.position or ""
                if search_keyword:
                    encoded_keyword = quote(search_keyword)
                    search_url = f"{self.job_search_url}?query={encoded_keyword}"
                    logger.info(f"使用 URL 参数搜索: {search_url}")
                    await self.browser.navigate(search_url)
                    await asyncio.sleep(2)
            except Exception as e2:
                logger.error(f"URL 参数搜索也失败: {e2}")
                raise
    
    async def _apply_filters(self, params: SearchParams):
        """应用筛选条件"""
        try:
            # 等待筛选器加载
            await asyncio.sleep(1)
            
            # 薪资筛选
            if params.salary_min or params.salary_max:
                await self._filter_salary(params.salary_min, params.salary_max)
            
            # 经验筛选
            if params.experience:
                await self._filter_experience(params.experience)
            
            # 地点筛选
            if params.location:
                await self._filter_location(params.location)
            
            # 学历筛选
            if params.education:
                await self._filter_education(params.education)
            
            # 公司规模筛选
            if params.company_size:
                await self._filter_company_size(params.company_size)
            
            await asyncio.sleep(2)  # 等待筛选结果加载
            
        except Exception as e:
            logger.warning(f"应用筛选条件失败: {e}，继续执行")
    
    async def _filter_salary(self, salary_min: Optional[int], salary_max: Optional[int]):
        """筛选薪资"""
        try:
            # 这里需要根据实际网站结构调整
            logger.debug(f"筛选薪资: {salary_min}-{salary_max}")
            
            # 查找薪资筛选器
            salary_selectors = [
                ".salary-filter",
                "[data-filter='salary']",
                ".filter-salary"
            ]
            
            for selector in salary_selectors:
                try:
                    await self.browser.wait_for_selector(selector, timeout=2000)
                    # 根据实际情况点击相应的薪资范围
                    # 这里作为示例，实际需要根据网站结构调整
                    break
                except:
                    continue
        except Exception as e:
            logger.debug(f"薪资筛选失败: {e}")
    
    async def _filter_experience(self, experience: str):
        """筛选经验要求"""
        logger.debug(f"筛选经验: {experience}")
    
    async def _filter_location(self, location: str):
        """筛选地点"""
        logger.debug(f"筛选地点: {location}")
    
    async def _filter_education(self, education: str):
        """筛选学历"""
        logger.debug(f"筛选学历: {education}")
    
    async def _filter_company_size(self, company_size: str):
        """筛选公司规模"""
        logger.debug(f"筛选公司规模: {company_size}")
    
    async def _extract_page_jobs(self) -> List[Dict[str, Any]]:
        """提取当前页的岗位（优先使用 DOM 查询，备用 Stagehand extract）"""
        try:
            # 等待页面加载
            await asyncio.sleep(2)
            
            # 使用 Playwright 直接滚动页面以加载更多内容
            await self._scroll_to_load_content()
            
            # 优先使用 DOM 查询（更可靠，不依赖 LLM）
            logger.info("优先使用 DOM 查询提取岗位信息...")
            try:
                jobs = await self._extract_page_jobs_dom()
                if jobs and len(jobs) > 0:
                    logger.info(f"使用 DOM 查询成功提取 {len(jobs)} 个岗位")
                    return jobs
                else:
                    logger.warning("DOM 查询未找到岗位，尝试 Stagehand extract...")
            except Exception as e:
                logger.warning(f"DOM 查询失败: {e}，尝试 Stagehand extract...")
            
            # 备用方案：使用 Stagehand extract（如果 DOM 查询失败）
            logger.info("使用 Stagehand extract 方法提取岗位信息...")
            
            extraction_schema = {
                "jobs": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "职位名称"},
                            "salary": {"type": "string", "description": "薪资范围"},
                            "company": {"type": "string", "description": "公司名称"},
                            "location": {"type": "string", "description": "工作地点"},
                            "experience": {"type": "string", "description": "经验要求"},
                            "education": {"type": "string", "description": "学历要求"},
                            "company_info": {"type": "string", "description": "公司信息（规模、行业等）"},
                            "link": {"type": "string", "description": "职位详情链接"}
                        },
                        "required": ["title", "company"]
                    }
                }
            }
            
            extraction_instruction = """从当前页面提取所有可见的岗位信息。
每个岗位应包含：职位名称、薪资、公司名称、工作地点、经验要求、学历要求、公司信息、职位链接。
请提取页面上所有可见的岗位，返回 JSON 数组格式。"""
            
            try:
                result = await self.browser.extract(extraction_instruction, schema=extraction_schema)
                
                # 处理提取结果
                if isinstance(result, dict):
                    if "jobs" in result:
                        jobs = result["jobs"]
                    elif "data" in result:
                        jobs = result["data"] if isinstance(result["data"], list) else [result["data"]]
                    else:
                        jobs = result if isinstance(result, list) else []
                elif isinstance(result, list):
                    jobs = result
                else:
                    logger.warning(f"提取结果格式异常: {type(result)}")
                    jobs = []
                
                # 验证和清理数据
                valid_jobs = []
                for job in jobs:
                    if isinstance(job, dict) and job.get("title"):
                        job_data = {
                            "title": self._beautify_text(job.get("title", "")),
                            "salary": job.get("salary", "").strip(),
                            "company": self._beautify_text(job.get("company", "")),
                            "location": self._beautify_text(job.get("location", "")),
                            "experience": self._beautify_text(job.get("experience", "")),
                            "education": self._beautify_text(job.get("education", "")),
                            "company_info": self._beautify_text(job.get("company_info", "")),
                            "link": job.get("link", "").strip(),
                            "source": "boss直聘"
                        }
                        valid_jobs.append(job_data)
                
                logger.info(f"使用 Stagehand extract 成功提取 {len(valid_jobs)} 个岗位")
                return valid_jobs
                
            except Exception as e:
                logger.warning(f"使用 Stagehand extract 提取失败: {e}")
                # 如果 Stagehand 也失败，返回空列表或尝试 LLM 提取
                return await self._extract_with_llm()
            
        except Exception as e:
            logger.error(f"提取页面岗位失败: {e}")
            # 最后备用方案：使用 LLM 提取
            return await self._extract_with_llm()
    
    async def _extract_page_jobs_dom(self) -> List[Dict[str, Any]]:
        """使用 DOM 查询提取岗位（优先方案）"""
        try:
            jobs = []
            
            # 检查 page 对象是否可用
            if not self.browser.page:
                logger.warning("page 对象不可用")
                return []
            
            # 尝试使用 Playwright 的 query_selector_all 方法
            # Stagehand 的 page 可能包装了 Playwright page，尝试直接访问
            page_obj = self.browser.page
            
            # 检查是否有 query_selector_all 方法
            if not hasattr(page_obj, 'query_selector_all'):
                # 尝试访问底层的 Playwright page（如果 Stagehand 包装了它）
                if hasattr(page_obj, '_page') or hasattr(page_obj, 'page'):
                    page_obj = getattr(page_obj, '_page', None) or getattr(page_obj, 'page', None)
                
                if not page_obj or not hasattr(page_obj, 'query_selector_all'):
                    logger.warning("page 对象不支持 query_selector_all，尝试使用 evaluate 查询")
                    # 使用 evaluate 直接查询 DOM
                    return await self._extract_with_evaluate()
            
            # 等待岗位列表加载（使用简单的等待）
            await asyncio.sleep(2)
            
            # 获取所有岗位项
            job_item_selectors = [
                ".job-primary",
                ".job-card",
                ".job-item",
                "[class*='job-primary']",
                "[class*='job-card']",
                "li[class*='job']",
                "div[class*='job']"
            ]
            
            job_items = []
            for selector in job_item_selectors:
                try:
                    items = await page_obj.query_selector_all(selector)
                    if items and len(items) > 0:
                        job_items = items
                        logger.info(f"使用选择器 {selector} 找到 {len(items)} 个岗位项")
                        break
                except Exception as e:
                    logger.debug(f"选择器 {selector} 查询失败: {e}")
                    continue
            
            if not job_items:
                logger.warning("未找到任何岗位项，尝试使用 evaluate 查询")
                return await self._extract_with_evaluate()
            
            logger.info(f"找到 {len(job_items)} 个岗位项，开始依次点击并提取详情...")
            
            # 依次点击每个岗位，打开右侧详情并提取信息
            # 注意：不直接使用job_items的元素句柄，而是通过索引重新查询，避免翻页后元素失效
            for idx in range(len(job_items)):
                try:
                    # 重新查询当前索引的元素（避免翻页后元素失效）
                    current_selector = None
                    for selector in job_item_selectors:
                        try:
                            items = await page_obj.query_selector_all(selector)
                            if items and len(items) > idx:
                                current_selector = selector
                                break
                        except:
                            continue
                    
                    if not current_selector:
                        logger.debug(f"无法重新查询第 {idx + 1} 个岗位元素，跳过")
                        continue
                    
                    items = await page_obj.query_selector_all(current_selector)
                    if not items or len(items) <= idx:
                        logger.debug(f"第 {idx + 1} 个岗位元素不存在，跳过")
                        continue
                    
                    item = items[idx]
                    
                    # 滚动到元素可见区域（添加错误处理）
                    try:
                        if hasattr(item, 'scroll_into_view_if_needed'):
                            await item.scroll_into_view_if_needed()
                        elif hasattr(item, 'scrollIntoViewIfNeeded'):
                            await item.scrollIntoViewIfNeeded()
                        await asyncio.sleep(0.3)
                    except Exception as scroll_error:
                        # 如果滚动失败，记录但继续处理
                        logger.debug(f"滚动第 {idx + 1} 个岗位元素失败: {scroll_error}")
                    
                    # 先提取列表中的基本信息
                    job_data = await self._extract_job_info(item)
                    if not job_data or not job_data.get("title"):
                        logger.debug(f"第 {idx + 1} 个岗位基本信息提取失败，跳过")
                        continue
                    
                    # 点击职位项，打开右侧详情面板
                    logger.debug(f"点击第 {idx + 1} 个岗位: {job_data.get('title', 'N/A')}，等待详情加载...")
                    
                    # 查找可点击的元素（职位标题链接或整个职位项）
                    clickable = None
                    click_selectors = [
                        "a.job-title",
                        "a.job-name",
                        ".job-name a",
                        "a[href*='/job_detail']",
                        "a[href*='/job/']"
                    ]
                    
                    for selector in click_selectors:
                        try:
                            clickable = await item.query_selector(selector)
                            if clickable:
                                break
                        except:
                            continue
                    
                    # 如果没有找到链接，尝试点击整个项
                    if not clickable:
                        clickable = item
                    
                    # 点击打开详情
                    try:
                        # 尝试多种点击方式
                        clicked = False
                        
                        # 方式1: 使用 Playwright 的 click 方法
                        if hasattr(clickable, 'click'):
                            try:
                                await clickable.click(timeout=2000)
                                clicked = True
                            except:
                                pass
                        
                        # 方式2: 使用 JavaScript 点击
                        if not clicked:
                            try:
                                await page_obj.evaluate("(el) => { if (el) el.click(); }", clickable)
                                clicked = True
                            except:
                                pass
                        
                        # 方式3: 使用鼠标事件模拟点击
                        if not clicked and hasattr(page_obj, 'mouse'):
                            try:
                                box = await clickable.bounding_box()
                                if box:
                                    await page_obj.mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                                    clicked = True
                            except:
                                pass
                        
                        if not clicked:
                            logger.debug(f"无法点击第 {idx + 1} 个岗位，跳过详情提取")
                        else:
                            # 等待右侧详情面板加载
                            await asyncio.sleep(2)  # 增加等待时间确保详情加载
                            
                            # 从右侧详情面板提取详细信息
                            detail_info = await self._extract_job_detail_from_panel(page_obj)
                            
                            # 合并基本信息和详情信息
                            if detail_info:
                                job_data.update(detail_info)
                                logger.debug(f"✅ 成功获取第 {idx + 1} 个岗位的完整详情信息")
                            else:
                                logger.debug(f"⚠️ 第 {idx + 1} 个岗位详情提取失败，使用基本信息")
                    
                    except Exception as e:
                        logger.debug(f"点击第 {idx + 1} 个岗位失败: {e}，使用基本信息")
                    
                    jobs.append(job_data)
                    logger.info(f"✅ 已提取第 {idx + 1}/{len(job_items)} 个岗位: {job_data.get('title', 'N/A')}")
                    
                    # 限制提取数量，避免时间过长
                    if len(jobs) >= 30:  # 每页最多提取30个
                        logger.info(f"已达到单页提取上限（30个），停止提取")
                        break
                    
                except Exception as e:
                    # 检查是否是元素失效错误
                    error_msg = str(e)
                    if "not attached to the DOM" in error_msg or "detached" in error_msg.lower():
                        logger.debug(f"第 {idx + 1} 个岗位元素已失效（可能因页面变化），跳过")
                    else:
                        logger.warning(f"提取第 {idx + 1} 个岗位信息失败: {e}")
                    continue
            
            logger.info(f"成功提取 {len(jobs)} 个有效岗位")
            return jobs
            
        except Exception as e:
            logger.error(f"DOM 提取失败: {e}")
            # 尝试使用 evaluate 作为备用方案
            try:
                return await self._extract_with_evaluate()
            except:
                return []
    
    async def _scroll_to_load_content(self):
        """滚动页面以加载内容（优先使用 Playwright 直接滚动）"""
        try:
            # 优先使用 Playwright 直接滚动（更可靠，不依赖 LLM）
            if hasattr(self.browser.page, 'evaluate'):
                try:
                    # 获取页面高度
                    page_height = await self.browser.page.evaluate("document.body.scrollHeight")
                    viewport_height = await self.browser.page.evaluate("window.innerHeight")
                    
                    # 分步滚动以加载内容
                    scroll_steps = max(3, page_height // viewport_height)
                    scroll_distance = page_height // scroll_steps
                    
                    for step in range(scroll_steps):
                        scroll_to = scroll_distance * (step + 1)
                        await self.browser.page.evaluate(f"window.scrollTo(0, {scroll_to})")
                        await asyncio.sleep(0.5)  # 等待内容加载
                    
                    # 滚动回顶部
                    await self.browser.page.evaluate("window.scrollTo(0, 0)")
                    await asyncio.sleep(0.5)
                    
                    logger.debug("使用 Playwright 直接滚动完成")
                    return
                except Exception as e:
                    logger.debug(f"Playwright 滚动失败: {e}，尝试 Stagehand act...")
            
            # 备用方案：使用 Stagehand act（如果 Playwright 不可用）
            scroll_instructions = [
                "滚动到页面中间位置",
                "滚动到页面底部",
                "滚动回页面顶部"
            ]
            
            for instruction in scroll_instructions:
                try:
                    await self.browser.act(instruction)
                    await asyncio.sleep(0.8)
                except Exception as e:
                    logger.debug(f"执行滚动指令 '{instruction}' 失败: {e}")
            
        except Exception as e:
            logger.debug(f"滚动页面失败: {e}")
    
    async def _extract_job_info(self, element) -> Optional[Dict[str, Any]]:
        """从单个岗位元素中提取信息"""
        try:
            # 获取page对象用于执行JavaScript
            page_obj = self.browser.page
            if hasattr(page_obj, '_page') or hasattr(page_obj, 'page'):
                page_obj = getattr(page_obj, '_page', None) or getattr(page_obj, 'page', None)
            
            # 提取职位名称
            title = await element.query_selector(".job-name, .job-title, a.job-title")
            title_text = await title.text_content() if title else ""
            
            # 提取薪资 - 使用JavaScript获取真实文本（处理字体图标）
            salary = await element.query_selector(".salary, .job-limit, [class*='salary']")
            salary_text = ""
            if salary:
                # 使用JavaScript提取真实文本，处理字体图标编码
                try:
                    salary_js = """
                    (element) => {
                        if (!element) return '';
                        // 尝试多种方式获取文本
                        // 方法1: 使用innerText（通常比textContent更准确）
                        if (element.innerText) {
                            return element.innerText.trim();
                        }
                        // 方法2: 遍历子节点，获取文本节点内容
                        let text = '';
                        const walker = document.createTreeWalker(
                            element,
                            NodeFilter.SHOW_TEXT,
                            null,
                            false
                        );
                        let node;
                        while (node = walker.nextNode()) {
                            text += node.textContent;
                        }
                        if (text.trim()) {
                            return text.trim();
                        }
                        // 方法3: 使用textContent作为后备
                        return element.textContent ? element.textContent.trim() : '';
                    }
                    """
                    salary_text = await page_obj.evaluate(salary_js, salary) if page_obj else ""
                    if not salary_text:
                        salary_text = await salary.text_content() if salary else ""
                except Exception as e:
                    logger.debug(f"JavaScript提取薪资失败: {e}，使用text_content")
                    salary_text = await salary.text_content() if salary else ""
            
            # 解码薪资文本（处理字体图标）
            salary_text = self._decode_salary_text(salary_text) if salary_text else ""
            
            # 如果文本提取失败或提取到的是乱码（字体图标编码），使用视觉模型OCR
            if (not salary_text or not self._is_valid_salary_text(salary_text)) and settings.use_vision_ocr:
                try:
                    salary_text = await self._extract_salary_with_vision(page_obj, salary)
                    if salary_text:
                        logger.debug(f"使用视觉模型OCR提取薪资成功: {salary_text}")
                except Exception as e:
                    logger.debug(f"视觉模型OCR提取薪资失败: {e}")
            
            # 提取公司名称
            company = await element.query_selector(".company-name, .company-text")
            company_text = await company.text_content() if company else ""
            
            # 提取地点
            location = await element.query_selector(".job-area, .job-location")
            location_text = await location.text_content() if location else ""
            
            # 提取经验要求
            experience = await element.query_selector(".job-limit, .tag-list")
            experience_text = await experience.text_content() if experience else ""
            
            # 提取公司信息
            company_info = await element.query_selector(".company-info, .info-text")
            company_info_text = await company_info.text_content() if company_info else ""
            
            # 提取职位链接
            link_elem = await element.query_selector("a.job-title, a.job-name")
            job_link = ""
            if link_elem:
                href = await link_elem.get_attribute("href")
                if href:
                    job_link = href if href.startswith("http") else f"{self.base_url}{href}"
            
            # 基础清理
            title_cleaned = self._beautify_text(title_text) if title_text else ""
            company_cleaned = self._beautify_text(company_text) if company_text else ""
            location_cleaned = self._beautify_text(location_text) if location_text else ""
            experience_cleaned = self._beautify_text(experience_text) if experience_text else ""
            company_info_cleaned = self._beautify_text(company_info_text) if company_info_text else ""
            
            # 使用AI进一步清理（如果启用）
            if settings.use_ai_clean_text:
                if company_info_cleaned and len(company_info_cleaned) > 50:
                    company_info_cleaned = await self._clean_text_with_ai(company_info_cleaned, "公司信息")
            
            return {
                "title": title_cleaned,
                "salary": salary_text.strip() if salary_text else "",
                "company": company_cleaned,
                "location": location_cleaned,
                "experience": experience_cleaned,
                "company_info": company_info_cleaned,
                "link": job_link,
                "source": "boss直聘"
            }
        except Exception as e:
            logger.debug(f"提取单个岗位信息失败: {e}")
            return None
    
    async def _extract_salary_with_vision(self, page_obj, salary_element) -> Optional[str]:
        """
        使用视觉模型OCR提取薪资文本（处理字体图标编码）
        
        Args:
            page_obj: Playwright page对象
            salary_element: 薪资元素句柄
            
        Returns:
            提取到的薪资文本
        """
        try:
            # 对薪资元素进行截图
            if not hasattr(salary_element, 'screenshot'):
                logger.debug("元素不支持截图，跳过视觉OCR")
                return None
            
            screenshot_bytes = await salary_element.screenshot()
            if not screenshot_bytes:
                logger.debug("薪资元素截图失败")
                return None
            
            # 将截图转换为base64
            screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
            
            # 使用视觉模型OCR识别
            from openai import AsyncOpenAI
            import httpx
            
            # 创建OpenAI客户端（使用硅基流动API）
            client = AsyncOpenAI(
                api_key=settings.siji_api_key,
                base_url=settings.siji_api_url,
                http_client=httpx.AsyncClient(timeout=30.0)
            )
            
            # 使用视觉模型识别图片中的文字
            response = await client.chat.completions.create(
                model=settings.vision_model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "请识别这张图片中的薪资范围文字，只返回薪资文本（例如：15-22K），不要有其他解释。"
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{screenshot_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=50,
                temperature=0.1
            )
            
            salary_text = response.choices[0].message.content.strip()
            
            # 清理提取的文本
            import re
            # 只保留数字、K、k、万、-、~等字符
            salary_text = re.sub(r'[^\dKk万\-~\.]', '', salary_text)
            
            return salary_text if salary_text else None
            
        except Exception as e:
            logger.debug(f"视觉模型OCR提取薪资失败: {e}")
            return None
    
    async def _extract_job_detail_from_panel(self, page_obj) -> Optional[Dict[str, Any]]:
        """从右侧详情面板提取详细信息"""
        try:
            # 等待详情面板加载
            await asyncio.sleep(0.5)
            
            # 使用 JavaScript 提取右侧详情面板的信息
            detail_js = """
            () => {
                const detail = {};
                
                // 查找右侧详情面板（通常在右侧边栏或弹窗中）
                const panelSelectors = [
                    '.job-detail-panel',
                    '.job-detail-sidebar',
                    '.detail-panel',
                    '.job-info-panel',
                    '[class*="detail-panel"]',
                    '[class*="job-detail"]',
                    '.detail-content',
                    '.job-description',
                    '.job-detail-box',
                    '.detail-box'
                ];
                
                let panel = null;
                for (const selector of panelSelectors) {
                    panel = document.querySelector(selector);
                    if (panel) break;
                }
                
                // 如果没找到面板，尝试查找右侧固定区域
                if (!panel) {
                    const rightSide = document.querySelector('[class*="right"], [class*="sidebar"], [class*="detail"]');
                    if (rightSide && rightSide.textContent && rightSide.textContent.length > 100) {
                        panel = rightSide;
                    }
                }
                
                if (!panel) {
                    // 尝试查找弹窗或模态框
                    const modals = document.querySelectorAll('.modal, .dialog, [class*="modal"], [class*="dialog"]');
                    for (const modal of modals) {
                        if (modal.textContent && modal.textContent.length > 200) {
                            panel = modal;
                            break;
                        }
                    }
                }
                
                if (!panel) {
                    // 如果还是找不到，尝试查找包含职位详情的任何区域
                    const allPanels = document.querySelectorAll('[class*="job"], [class*="detail"], [class*="info"]');
                    for (const p of allPanels) {
                        if (p.textContent && p.textContent.length > 200 && p.offsetHeight > 100) {
                            panel = p;
                            break;
                        }
                    }
                }
                
                if (panel) {
                    // 提取职位描述
                    const descSelectors = [
                        '.job-description',
                        '.description',
                        '[class*="description"]',
                        '.job-detail-content',
                        '.detail-content',
                        '.job-text',
                        '[class*="job-text"]'
                    ];
                    
                    for (const sel of descSelectors) {
                        const descEl = panel.querySelector(sel);
                        if (descEl && descEl.textContent && descEl.textContent.trim().length > 50) {
                            let text = descEl.textContent.trim();
                            // 移除网站相关文本
                            text = text.replace(/BOSS直聘|boss直聘|Boss直聘|BOSS直聘网|直聘|zhipin\.com|www\.zhipin\.com/gi, '');
                            detail.description = text;
                            break;
                        }
                    }
                    
                    // 如果没有找到描述，使用整个面板的文本（但限制长度）
                    if (!detail.description && panel.textContent) {
                        let fullText = panel.textContent.trim();
                        // 移除网站相关文本
                        fullText = fullText.replace(/BOSS直聘|boss直聘|Boss直聘|BOSS直聘网|直聘|zhipin\.com|www\.zhipin\.com/gi, '');
                        if (fullText.length > 100) {
                            detail.description = fullText.substring(0, 2000);
                        }
                    }
                    
                    // 提取职位要求
                    const reqSelectors = [
                        '.job-requirement',
                        '.requirement',
                        '[class*="requirement"]',
                        '.job-requirements',
                        '.requirements'
                    ];
                    
                    for (const sel of reqSelectors) {
                        const reqEl = panel.querySelector(sel);
                        if (reqEl && reqEl.textContent) {
                            let text = reqEl.textContent.trim();
                            // 移除网站相关文本
                            text = text.replace(/BOSS直聘|boss直聘|Boss直聘|BOSS直聘网|直聘|zhipin\.com|www\.zhipin\.com/gi, '');
                            detail.requirements = text;
                            break;
                        }
                    }
                    
                    // 提取更详细的薪资信息（使用innerText获取真实文本）
                    const salaryEl = panel.querySelector('.salary, [class*="salary"], .job-salary, .salary-text');
                    if (salaryEl) {
                        // 优先使用innerText（能获取可见文本，而不是字体图标Unicode）
                        detail.salary_detail = salaryEl.innerText ? salaryEl.innerText.trim() : (salaryEl.textContent ? salaryEl.textContent.trim() : '');
                    }
                    
                    // 提取职位标签/技能要求
                    const tags = panel.querySelectorAll('.tag, .skill-tag, [class*="tag"], .label');
                    if (tags.length > 0) {
                        detail.tags = Array.from(tags).map(t => t.textContent?.trim()).filter(Boolean).slice(0, 10);
                    }
                    
                    // 提取公司详细信息
                    const companyDetail = panel.querySelector('.company-detail, [class*="company-detail"], .company-info');
                    if (companyDetail && companyDetail.textContent) {
                        let text = companyDetail.textContent.trim();
                        // 移除网站相关文本
                        text = text.replace(/BOSS直聘|boss直聘|Boss直聘|BOSS直聘网|直聘|zhipin\.com|www\.zhipin\.com/gi, '');
                        detail.company_detail = text;
                    }
                    
                    // 提取学历要求
                    const eduEl = panel.querySelector('[class*="education"], [class*="学历"], .education');
                    if (eduEl && eduEl.textContent) {
                        detail.education = eduEl.textContent.trim();
                    }
                    
                    // 提取经验要求（更详细）
                    const expEl = panel.querySelector('[class*="experience"], [class*="经验"], .experience');
                    if (expEl && expEl.textContent) {
                        detail.experience_detail = expEl.textContent.trim();
                    }
                }
                
                return detail;
            }
            """
            
            detail_info = await page_obj.evaluate(detail_js)
            
            if isinstance(detail_info, dict) and detail_info:
                # 格式化返回的数据，并美化文本字段
                result = {}
                if detail_info.get("description"):
                    cleaned = self._beautify_text(detail_info["description"])
                    if settings.use_ai_clean_text and cleaned:
                        cleaned = await self._clean_text_with_ai(cleaned, "职位描述")
                    result["description"] = cleaned
                if detail_info.get("requirements"):
                    cleaned = self._beautify_text(detail_info["requirements"])
                    if settings.use_ai_clean_text and cleaned:
                        cleaned = await self._clean_text_with_ai(cleaned, "职位要求")
                    result["requirements"] = cleaned
                if detail_info.get("salary_detail"):
                    result["salary_detail"] = self._beautify_text(detail_info["salary_detail"])
                if detail_info.get("tags"):
                    # tags是数组，保持原样
                    result["tags"] = detail_info["tags"]
                if detail_info.get("company_detail"):
                    cleaned = self._beautify_text(detail_info["company_detail"])
                    if settings.use_ai_clean_text and cleaned:
                        cleaned = await self._clean_text_with_ai(cleaned, "公司信息")
                    result["company_detail"] = cleaned
                if detail_info.get("education"):
                    result["education"] = self._beautify_text(detail_info["education"])
                if detail_info.get("experience_detail"):
                    result["experience_detail"] = self._beautify_text(detail_info["experience_detail"])
                
                return result if result else None
            
            return None
            
        except Exception as e:
            logger.debug(f"从详情面板提取信息失败: {e}")
            return None
    
    async def _clean_text_with_ai(self, text: str, field_name: str = "文本") -> str:
        """
        使用AI清理文本，移除水印、广告、无关信息等
        
        Args:
            text: 需要清理的文本
            field_name: 字段名称（用于提示）
            
        Returns:
            清理后的文本
        """
        if not text or not self.llm:
            return text
        
        # 如果文本太短，不需要AI清理
        if len(text) < 50:
            return text
        
        try:
            # 限制文本长度，避免token过多
            text_to_clean = text[:2000] if len(text) > 2000 else text
            
            system_prompt = """你是一个专业的文本清理助手。你的任务是清理文本中的无关信息，包括：
1. 网站水印和标识（如"BOSS直聘"、"boss直聘"、"直聘"等）
2. 广告内容
3. 导航链接和按钮文字
4. 重复的网站名称
5. 无关的提示信息（如"立即沟通"、"收藏"等）
6. 版权信息
7. 其他与核心内容无关的文本

请只返回清理后的有效内容，保持原文的格式和结构。不要添加任何解释或说明。如果文本已经是干净的，直接返回原文本。"""
            
            user_prompt = f"""请清理以下{field_name}文本，移除所有水印、广告、网站标识等无关信息，只保留有效内容：

{text_to_clean}"""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            cleaned_text = await self.llm.chat(messages, temperature=0.1, max_tokens=min(2000, len(text) * 2))
            
            # 如果AI返回的文本比原文本短很多，可能是清理过度，使用原文本
            if cleaned_text and len(cleaned_text) > len(text) * 0.3:
                return cleaned_text.strip()
            else:
                # 如果清理后文本太短，返回原文本（可能AI理解有误）
                logger.debug(f"AI清理后文本过短，使用原文本")
                return text
                
        except Exception as e:
            logger.debug(f"AI清理文本失败: {e}，返回原文本")
            return text
    
    async def _extract_with_evaluate(self) -> List[Dict[str, Any]]:
        """使用 JavaScript evaluate 直接查询 DOM（备用方案）"""
        try:
            if not self.browser.page:
                return []
            
            page_obj = self.browser.page
            # 尝试访问底层的 Playwright page
            if hasattr(page_obj, '_page') or hasattr(page_obj, 'page'):
                page_obj = getattr(page_obj, '_page', None) or getattr(page_obj, 'page', None)
            
            if not page_obj or not hasattr(page_obj, 'evaluate'):
                logger.warning("page 对象不支持 evaluate")
                return []
            
            # 使用 JavaScript 直接查询 DOM
            jobs_js = """
            () => {
                const jobs = [];
                const selectors = [
                    '.job-primary',
                    '.job-card',
                    '.job-item',
                    '[class*="job-primary"]',
                    '[class*="job-card"]'
                ];
                
                let elements = [];
                for (const selector of selectors) {
                    elements = document.querySelectorAll(selector);
                    if (elements.length > 0) break;
                }
                
                elements.forEach((el, idx) => {
                    if (idx >= 50) return; // 限制最多50个
                    
                    const titleEl = el.querySelector('.job-name, .job-title, a.job-title, [class*="job-name"]');
                    const salaryEl = el.querySelector('.salary, .job-limit, [class*="salary"]');
                    const companyEl = el.querySelector('.company-name, .company-text, [class*="company-name"]');
                    const locationEl = el.querySelector('.job-area, .job-location, [class*="job-area"]');
                    const linkEl = el.querySelector('a.job-title, a.job-name, a[href*="/job_detail"]');
                    
                    if (titleEl) {
                        // 使用innerText获取薪资真实文本（处理字体图标）
                        let salaryText = '';
                        if (salaryEl) {
                            salaryText = salaryEl.innerText ? salaryEl.innerText.trim() : (salaryEl.textContent ? salaryEl.textContent.trim() : '');
                        }
                        
                        jobs.push({
                            title: titleEl.textContent?.trim() || '',
                            salary: salaryText,
                            company: companyEl?.textContent?.trim() || '',
                            location: locationEl?.textContent?.trim() || '',
                            link: linkEl?.href || ''
                        });
                    }
                });
                
                return jobs;
            }
            """
            
            jobs = await page_obj.evaluate(jobs_js)
            
            if isinstance(jobs, list) and len(jobs) > 0:
                # 格式化数据
                formatted_jobs = []
                for job in jobs:
                    if isinstance(job, dict) and job.get("title"):
                        formatted_jobs.append({
                            "title": self._beautify_text(job.get("title", "")),
                            "salary": job.get("salary", "").strip(),
                            "company": self._beautify_text(job.get("company", "")),
                            "location": self._beautify_text(job.get("location", "")),
                            "experience": "",
                            "education": "",
                            "company_info": "",
                            "link": job.get("link", "").strip(),
                            "source": "boss直聘"
                        })
                
                logger.info(f"使用 evaluate 成功提取 {len(formatted_jobs)} 个岗位")
                return formatted_jobs
            
            return []
        except Exception as e:
            logger.error(f"使用 evaluate 提取失败: {e}")
            return []
    
    async def _extract_with_llm(self) -> List[Dict[str, Any]]:
        """使用 LLM 提取岗位信息（最后备用方案）"""
        try:
            # 获取页面 HTML
            if not self.browser.page:
                return []
            
            html_content = await self.browser.page.content()
            
            # 使用 LLM 提取
            extraction_instructions = "从页面中提取所有岗位信息，包括职位名称、薪资、公司、地点、经验要求等，返回 JSON 数组格式"
            
            result = await self.llm.extract_page_data(html_content, extraction_instructions)
            
            if isinstance(result, list):
                return result
            elif isinstance(result, dict) and "jobs" in result:
                return result["jobs"]
            else:
                return []
        except Exception as e:
            logger.error(f"使用 LLM 提取失败: {e}")
            return []
    
    async def _go_to_next_page(self) -> bool:
        """翻到下一页"""
        try:
            # 查找下一页按钮
            next_selectors = [
                ".pagination .next:not(.disabled)",
                ".next-page:not(.disabled)",
                "a[aria-label='下一页']",
                "button:has-text('下一页')"
            ]
            
            for selector in next_selectors:
                try:
                    await self.browser.click(selector, timeout=2000)
                    return True
                except:
                    continue
            
            return False
        except Exception as e:
            logger.debug(f"翻页失败: {e}")
            return False

