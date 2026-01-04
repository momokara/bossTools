"""自然语言解析工具"""
from typing import Dict, Any, Optional
from loguru import logger


class SearchParams:
    """搜索参数数据类"""
    
    def __init__(self, data: Dict[str, Any]):
        self.type: str = data.get("type", "job")  # resume 或 job
        self.keywords: str = data.get("keywords", "")
        self.position: str = data.get("position", "")
        self.skills: list[str] = data.get("skills", [])
        self.salary_min: Optional[int] = data.get("salary_min")
        self.salary_max: Optional[int] = data.get("salary_max")
        self.experience: str = data.get("experience", "")
        self.location: str = data.get("location", "")
        self.education: str = data.get("education", "")
        self.company_size: str = data.get("company_size", "")
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "type": self.type,
            "keywords": self.keywords,
            "position": self.position,
            "skills": self.skills,
            "salary_min": self.salary_min,
            "salary_max": self.salary_max,
            "experience": self.experience,
            "location": self.location,
            "education": self.education,
            "company_size": self.company_size
        }
    
    def __repr__(self):
        return f"SearchParams(type={self.type}, keywords={self.keywords}, position={self.position})"


def validate_search_params(params: SearchParams) -> bool:
    """
    验证搜索参数
    
    Args:
        params: 搜索参数
        
    Returns:
        是否有效
    """
    if params.type not in ["resume", "job"]:
        logger.warning(f"无效的搜索类型: {params.type}")
        return False
    
    if not params.keywords and not params.position:
        logger.warning("搜索关键词和职位名称为空")
        return False
    
    return True


def normalize_search_params(params: Dict[str, Any]) -> SearchParams:
    """
    规范化搜索参数
    
    Args:
        params: 原始搜索参数字典
        
    Returns:
        规范化的搜索参数对象
    """
    # 确保类型正确
    if "type" in params:
        if "简历" in str(params.get("type", "")) or params.get("type") == "resume":
            params["type"] = "resume"
        else:
            params["type"] = "job"
    
    # 清理空值
    for key in ["skills", "salary_min", "salary_max"]:
        if key in params and params[key] is None:
            del params[key]
    
    return SearchParams(params)

