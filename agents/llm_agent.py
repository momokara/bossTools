"""硅基流动 LLM Agent"""
import json
from typing import Optional, Dict, Any, List
from loguru import logger
from openai import AsyncOpenAI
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
        
        # 使用 OpenAI SDK（兼容硅基流动 API）
        # 创建自定义 HTTP 客户端，明确不使用代理
        import httpx
        import os
        
        # 临时清除代理环境变量，确保不使用代理
        original_proxy_env = {}
        proxy_vars = ['HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy']
        for var in proxy_vars:
            if var in os.environ:
                original_proxy_env[var] = os.environ[var]
                del os.environ[var]
        
        # 创建自定义 HTTP 客户端（不使用代理）
        try:
            from httpx import AsyncHTTPTransport
            direct_transport = AsyncHTTPTransport(proxy=None, verify=True)
            self.http_client = httpx.AsyncClient(
                timeout=60.0,
                transport=direct_transport,
                proxy=None,
                trust_env=False  # 不信任环境变量，确保不使用代理
            )
        except Exception as e:
            logger.warning(f"创建自定义 HTTP 客户端失败: {e}，将使用默认客户端")
            self.http_client = httpx.AsyncClient(
                timeout=60.0,
                proxy=None,
                trust_env=False
            )
        
        # 创建 OpenAI 客户端（使用自定义 HTTP 客户端）
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.api_url,  # 硅基流动的 API 地址
            http_client=self.http_client  # 使用自定义客户端，不使用代理
        )
        
        logger.debug(f"LLM Agent 初始化: API_URL={self.api_url}, Model={self.model}")
        logger.debug("  使用 OpenAI SDK（直接连接，不使用代理）")
    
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
        try:
            # 详细记录请求参数
            logger.info("=" * 80)
            logger.info("📤 LLM 请求参数")
            logger.info(f"  Base URL: {self.api_url}")
            logger.info(f"  Model: {self.model}")
            logger.info(f"  Temperature: {temperature}")
            logger.info(f"  Max Tokens: {max_tokens}")
            logger.info(f"  Stream: {stream}")
            logger.info(f"  Messages Count: {len(messages)}")
            
            # 记录消息内容（部分）
            for i, msg in enumerate(messages):
                role = msg.get("role", "unknown")
                content = msg.get("content", "")
                content_preview = content[:200] + "..." if len(content) > 200 else content
                logger.info(f"  Message[{i}] ({role}): {content_preview}")
            logger.info("=" * 80)
            
            # 使用 OpenAI SDK 发送请求
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            # 记录响应信息
            logger.info("=" * 80)
            logger.info("📥 LLM 响应信息")
            if hasattr(response, 'usage') and response.usage:
                logger.info(f"  Usage - Prompt Tokens: {response.usage.prompt_tokens}")
                logger.info(f"  Usage - Completion Tokens: {response.usage.completion_tokens}")
                logger.info(f"  Usage - Total Tokens: {response.usage.total_tokens}")
            
            # 提取响应内容
            if stream:
                # 流式响应处理
                content_parts = []
                async for chunk in response:
                    if chunk.choices[0].delta.content:
                        content_parts.append(chunk.choices[0].delta.content)
                content = "".join(content_parts)
            else:
                content = response.choices[0].message.content
            
            logger.info(f"✅ LLM 请求成功，返回内容长度: {len(content)} 字符")
            logger.info("=" * 80)
            
            return content.strip() if content else ""
        
        except Exception as e:
            logger.error("=" * 80)
            logger.error("❌ LLM 请求失败")
            logger.error(f"  错误类型: {type(e).__name__}")
            logger.error(f"  错误信息: {str(e)}")
            logger.error(f"  请求 Base URL: {self.api_url}")
            logger.error(f"  请求 Model: {self.model}")
            logger.error("=" * 80)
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
            logger.info("🔍 开始解析搜索意图")
            logger.info(f"  查询内容: {user_query}")
            
            response = await self.chat(messages, temperature=0.3)
            
            logger.info("📝 开始解析 LLM 响应")
            logger.debug(f"  原始响应文本长度: {len(response)} 字符")
            logger.debug(f"  原始响应文本前500字符: {response[:500]}")
            
            # 尝试提取 JSON
            json_str = self._extract_json(response)
            logger.debug(f"  提取的 JSON 字符串长度: {len(json_str)} 字符")
            logger.debug(f"  提取的 JSON 字符串: {json_str[:500]}")
            
            result = json.loads(json_str)
            logger.info("✅ 成功解析搜索参数")
            logger.info(f"  解析结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
            return result
        except json.JSONDecodeError as e:
            logger.error("❌ JSON 解析失败")
            logger.error(f"  错误信息: {e.msg}")
            logger.error(f"  错误位置: line {e.lineno}, column {e.colno}")
            logger.error(f"  原始响应: {response if 'response' in locals() else 'N/A'}")
            # 返回默认结构
            logger.warning("⚠️  使用默认搜索参数结构")
            default_result = {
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
            logger.info(f"  默认结果: {json.dumps(default_result, ensure_ascii=False, indent=2)}")
            return default_result
        except Exception as e:
            logger.error("=" * 80)
            logger.error("❌ 解析搜索意图失败")
            logger.error(f"  错误类型: {type(e).__name__}")
            logger.error(f"  错误信息: {str(e)}")
            logger.error("=" * 80)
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
        # 关闭自定义 HTTP 客户端
        if hasattr(self, 'http_client'):
            await self.http_client.aclose()
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

