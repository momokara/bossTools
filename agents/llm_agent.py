"""硅基流动 LLM Agent"""
import json
from typing import Optional, Dict, Any, List
from loguru import logger
import httpx
from config.settings import settings


class LLMAgent:
    """硅基流动 LLM 交互 Agent"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        初始化 LLM Agent
        
        Args:
            api_key: API Key，默认使用配置中的值
            api_url: API URL，默认使用配置中的值
            model: 模型名称，默认使用配置中的值
        """
        self.api_key = api_key or settings.siji_api_key
        self.api_url = api_url or settings.siji_api_url
        self.model = model or settings.siji_model
        self.base_url = f"{self.api_url}/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> str:
        """
        发送聊天请求
        
        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}]
            temperature: 温度参数
            max_tokens: 最大 token 数
            stream: 是否使用流式响应
            
        Returns:
            LLM 响应内容
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        try:
            logger.debug(f"发送 LLM 请求: {messages[-1]['content'][:50]}...")
            response = await self.client.post(
                self.base_url,
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            logger.debug(f"LLM 响应: {content[:100]}...")
            return content.strip()
        
        except httpx.HTTPStatusError as e:
            logger.error(f"LLM API 请求失败: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"LLM 请求异常: {e}")
            raise
    
    async def parse_search_intent(self, user_query: str) -> Dict[str, Any]:
        """
        解析用户的搜索意图
        
        Args:
            user_query: 用户自然语言查询
            
        Returns:
            解析后的搜索参数
        """
        system_prompt = """你是一个智能搜索助手，负责将用户的自然语言查询转换为结构化的搜索参数。

用户可能会查询简历或岗位。你需要识别：
1. 搜索类型：resume（简历）或 job（岗位）
2. 搜索条件：关键词、职位、技能、薪资范围、经验要求等

请以 JSON 格式返回结果，格式如下：
{
    "type": "resume" 或 "job",
    "keywords": "关键词",
    "position": "职位名称",
    "skills": ["技能1", "技能2"],
    "salary_min": 最低薪资（可选，数字）,
    "salary_max": 最高薪资（可选，数字）,
    "experience": "经验要求"（如：1-3年、3-5年等）,
    "location": "地点"（可选）,
    "education": "学历要求"（可选）,
    "company_size": "公司规模"（可选）
}

只返回 JSON，不要有其他解释文字。"""
        
        user_prompt = f"请解析以下查询并返回结构化搜索参数：{user_query}"
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = await self.chat(messages, temperature=0.3)
            # 尝试提取 JSON
            json_str = self._extract_json(response)
            result = json.loads(json_str)
            logger.info(f"解析搜索意图: {result}")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析失败: {e}, 响应: {response}")
            # 返回默认结构
            return {
                "type": "job" if "岗位" in user_query or "职位" in user_query else "resume",
                "keywords": user_query,
                "position": "",
                "skills": [],
                "salary_min": None,
                "salary_max": None,
                "experience": "",
                "location": "",
                "education": "",
                "company_size": ""
            }
        except Exception as e:
            logger.error(f"解析搜索意图失败: {e}")
            raise
    
    def _extract_json(self, text: str) -> str:
        """从文本中提取 JSON 字符串"""
        # 尝试找到 JSON 对象
        start = text.find("{")
        end = text.rfind("}") + 1
        
        if start != -1 and end > start:
            return text[start:end]
        
        # 如果找不到，尝试找到代码块
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            return text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            return text[start:end].strip()
        
        return text.strip()
    
    async def extract_page_data(
        self,
        page_html: str,
        extraction_instructions: str
    ) -> Dict[str, Any]:
        """
        从页面 HTML 中提取结构化数据
        
        Args:
            page_html: 页面 HTML 内容（可能截断）
            extraction_instructions: 提取指令
            
        Returns:
            提取的数据字典
        """
        system_prompt = """你是一个数据提取专家，负责从 HTML 内容中提取结构化数据。

根据用户提供的提取指令，从 HTML 中提取相关信息并以 JSON 格式返回。

只返回 JSON 数据，不要有其他解释。"""
        
        user_prompt = f"""请从以下 HTML 中提取数据：

提取要求：{extraction_instructions}

HTML 内容：
{page_html[:10000]}  # 限制长度避免 token 过多
"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = await self.chat(messages, temperature=0.2, max_tokens=2000)
            json_str = self._extract_json(response)
            result = json.loads(json_str)
            return result
        except Exception as e:
            logger.error(f"提取页面数据失败: {e}")
            return {}
    
    async def close(self):
        """关闭 HTTP 客户端"""
        await self.client.aclose()
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

