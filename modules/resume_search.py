"""简历检索模块"""
import asyncio
from typing import List, Dict, Any, Optional
from loguru import logger
from agents.browser_agent import BrowserAgent
from agents.llm_agent import LLMAgent
from utils.nlp_parser import SearchParams
from config.settings import settings


class ResumeSearch:
    """简历检索模块"""
    
    def __init__(self, browser_agent: BrowserAgent, llm_agent: LLMAgent):
        """
        初始化简历检索模块
        
        Args:
            browser_agent: 浏览器 Agent 实例
            llm_agent: LLM Agent 实例
        """
        self.browser = browser_agent
        self.llm = llm_agent
        self.base_url = settings.boss_base_url
        self.resume_search_url = f"{self.base_url}/web/geek/resume"
    
    async def search(self, params: SearchParams, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        搜索简历
        
        Args:
            params: 搜索参数
            max_results: 最大结果数量，默认使用配置中的值
            
        Returns:
            简历列表
        """
        max_results = max_results or settings.max_search_results
        
        try:
            logger.info(f"开始搜索简历: {params.keywords}")
            
            # 导航到简历搜索页面
            await self.browser.navigate(self.resume_search_url)
            await asyncio.sleep(2)
            
            # 输入搜索关键词
            await self._enter_search_keywords(params)
            
            # 应用筛选条件
            await self._apply_filters(params)
            
            # 等待搜索结果加载
            await asyncio.sleep(2)
            
            # 提取搜索结果
            resumes = []
            page = 1
            max_pages = (max_results // 10) + 1  # 假设每页10条
            
            while len(resumes) < max_results and page <= max_pages:
                logger.info(f"正在提取第 {page} 页简历...")
                
                # 提取当前页的简历
                page_resumes = await self._extract_page_resumes()
                resumes.extend(page_resumes)
                
                if len(resumes) >= max_results:
                    resumes = resumes[:max_results]
                    break
                
                # 尝试翻页
                if not await self._go_to_next_page():
                    logger.info("已到达最后一页")
                    break
                
                page += 1
                await asyncio.sleep(2)
            
            logger.info(f"共找到 {len(resumes)} 条简历")
            return resumes
            
        except Exception as e:
            logger.error(f"搜索简历失败: {e}")
            await self.browser.screenshot("resume_search_error.png")
            raise
    
    async def _enter_search_keywords(self, params: SearchParams):
        """输入搜索关键词"""
        try:
            # 查找搜索框
            search_selectors = [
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
                        ".btn-search"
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
            search_url = f"{self.resume_search_url}?query={params.keywords}"
            await self.browser.navigate(search_url)
            
        except Exception as e:
            logger.error(f"输入搜索关键词失败: {e}")
            raise
    
    async def _apply_filters(self, params: SearchParams):
        """应用筛选条件"""
        try:
            # 等待筛选器加载
            await asyncio.sleep(1)
            
            # 如果有技能要求，尝试筛选
            if params.skills:
                # Boss直聘可能没有直接的技能筛选，这里作为示例
                logger.info(f"筛选技能: {', '.join(params.skills)}")
            
            # 如果有经验要求，尝试筛选
            if params.experience:
                await self._filter_experience(params.experience)
            
            # 如果有地点要求，尝试筛选
            if params.location:
                await self._filter_location(params.location)
            
            # 如果有学历要求，尝试筛选
            if params.education:
                await self._filter_education(params.education)
            
            await asyncio.sleep(2)  # 等待筛选结果加载
            
        except Exception as e:
            logger.warning(f"应用筛选条件失败: {e}，继续执行")
    
    async def _filter_experience(self, experience: str):
        """筛选经验要求"""
        # 这里需要根据实际网站结构调整
        logger.debug(f"筛选经验: {experience}")
    
    async def _filter_location(self, location: str):
        """筛选地点"""
        logger.debug(f"筛选地点: {location}")
    
    async def _filter_education(self, education: str):
        """筛选学历"""
        logger.debug(f"筛选学历: {education}")
    
    async def _extract_page_resumes(self) -> List[Dict[str, Any]]:
        """提取当前页的简历"""
        try:
            resumes = []
            
            # 等待简历列表加载
            await self.browser.wait_for_selector(".resume-list, .geek-list, .list-item", timeout=5000)
            
            # 获取所有简历项
            resume_items = await self.browser.page.query_selector_all(
                ".resume-item, .geek-item, .list-item"
            )
            
            for item in resume_items:
                try:
                    # 提取简历信息
                    resume_data = await self._extract_resume_info(item)
                    if resume_data:
                        resumes.append(resume_data)
                except Exception as e:
                    logger.warning(f"提取简历信息失败: {e}")
                    continue
            
            return resumes
            
        except Exception as e:
            logger.error(f"提取页面简历失败: {e}")
            # 尝试使用 LLM 提取
            return await self._extract_with_llm()
    
    async def _extract_resume_info(self, element) -> Optional[Dict[str, Any]]:
        """从单个简历元素中提取信息"""
        try:
            # 提取姓名
            name = await element.query_selector(".name, .geek-name")
            name_text = await name.text_content() if name else ""
            
            # 提取职位
            position = await element.query_selector(".position, .job-title")
            position_text = await position.text_content() if position else ""
            
            # 提取经验
            experience = await element.query_selector(".experience, .work-years")
            experience_text = await experience.text_content() if experience else ""
            
            # 提取技能
            skills_elements = await element.query_selector_all(".skill, .tag")
            skills = []
            for skill_elem in skills_elements:
                skill_text = await skill_elem.text_content()
                if skill_text:
                    skills.append(skill_text.strip())
            
            # 提取其他信息
            other_info = await element.query_selector(".info, .summary")
            other_text = await other_info.text_content() if other_info else ""
            
            return {
                "name": name_text.strip() if name_text else "",
                "position": position_text.strip() if position_text else "",
                "experience": experience_text.strip() if experience_text else "",
                "skills": skills,
                "other_info": other_text.strip() if other_text else "",
                "source": "boss直聘"
            }
        except Exception as e:
            logger.debug(f"提取单个简历信息失败: {e}")
            return None
    
    async def _extract_with_llm(self) -> List[Dict[str, Any]]:
        """使用 LLM 提取简历信息（备用方案）"""
        try:
            # 获取页面 HTML
            html_content = await self.browser.page.content()
            
            # 使用 LLM 提取
            extraction_instructions = "从页面中提取所有简历信息，包括姓名、职位、经验、技能等，返回 JSON 数组格式"
            
            result = await self.llm.extract_page_data(html_content, extraction_instructions)
            
            if isinstance(result, list):
                return result
            elif isinstance(result, dict) and "resumes" in result:
                return result["resumes"]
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

