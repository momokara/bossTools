"""岗位检索模块"""
import asyncio
from typing import List, Dict, Any, Optional
from loguru import logger
from agents.browser_agent import BrowserAgent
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
            max_pages = (max_results // 10) + 1  # 假设每页10条
            
            while len(jobs) < max_results and page <= max_pages:
                logger.info(f"正在提取第 {page} 页岗位...")
                
                # 提取当前页的岗位
                page_jobs = await self._extract_page_jobs()
                jobs.extend(page_jobs)
                
                if len(jobs) >= max_results:
                    jobs = jobs[:max_results]
                    break
                
                # 尝试翻页
                if not await self._go_to_next_page():
                    logger.info("已到达最后一页")
                    break
                
                page += 1
                await asyncio.sleep(2)
            
            logger.info(f"共找到 {len(jobs)} 个岗位")
            return jobs
            
        except Exception as e:
            logger.error(f"搜索岗位失败: {e}")
            await self.browser.screenshot("job_search_error.png")
            raise
    
    async def _enter_search_keywords(self, params: SearchParams):
        """输入搜索关键词"""
        try:
            # 查找搜索框
            search_selectors = [
                "input[placeholder*='搜索职位']",
                "input[placeholder*='搜索']",
                "input[type='search']",
                ".search-input input",
                "#search-input"
            ]
            
            for selector in search_selectors:
                try:
                    await self.browser.wait_for_selector(selector, timeout=3000)
                    await self.browser.fill(selector, params.keywords or params.position)
                    await asyncio.sleep(0.5)
                    
                    # 按回车或点击搜索按钮
                    search_button_selectors = [
                        ".search-btn",
                        "button[type='submit']",
                        ".btn-search",
                        "button:has-text('搜索')"
                    ]
                    
                    for btn_selector in search_button_selectors:
                        try:
                            await self.browser.click(btn_selector, timeout=2000)
                            return
                        except:
                            continue
                    
                    # 如果找不到按钮，直接按回车
                    await self.browser.page.keyboard.press("Enter")
                    return
                except:
                    continue
            
            logger.warning("未找到搜索框，尝试使用 URL 参数搜索")
            # 备用方案：直接构造搜索 URL
            search_url = f"{self.job_search_url}?query={params.keywords}"
            await self.browser.navigate(search_url)
            
        except Exception as e:
            logger.error(f"输入搜索关键词失败: {e}")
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
        """提取当前页的岗位"""
        try:
            jobs = []
            
            # 等待岗位列表加载
            await self.browser.wait_for_selector(".job-list, .job-primary, .job-card", timeout=5000)
            
            # 获取所有岗位项
            job_items = await self.browser.page.query_selector_all(
                ".job-primary, .job-card, .job-item"
            )
            
            for item in job_items:
                try:
                    # 提取岗位信息
                    job_data = await self._extract_job_info(item)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"提取岗位信息失败: {e}")
                    continue
            
            return jobs
            
        except Exception as e:
            logger.error(f"提取页面岗位失败: {e}")
            # 尝试使用 LLM 提取
            return await self._extract_with_llm()
    
    async def _extract_job_info(self, element) -> Optional[Dict[str, Any]]:
        """从单个岗位元素中提取信息"""
        try:
            # 提取职位名称
            title = await element.query_selector(".job-name, .job-title, a.job-title")
            title_text = await title.text_content() if title else ""
            
            # 提取薪资
            salary = await element.query_selector(".salary, .job-limit")
            salary_text = await salary.text_content() if salary else ""
            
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
            
            return {
                "title": title_text.strip() if title_text else "",
                "salary": salary_text.strip() if salary_text else "",
                "company": company_text.strip() if company_text else "",
                "location": location_text.strip() if location_text else "",
                "experience": experience_text.strip() if experience_text else "",
                "company_info": company_info_text.strip() if company_info_text else "",
                "link": job_link,
                "source": "boss直聘"
            }
        except Exception as e:
            logger.debug(f"提取单个岗位信息失败: {e}")
            return None
    
    async def _extract_with_llm(self) -> List[Dict[str, Any]]:
        """使用 LLM 提取岗位信息（备用方案）"""
        try:
            # 获取页面 HTML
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

