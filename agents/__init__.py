"""Agent 模块"""
# 使用官方 Stagehand SDK
from .stagehand_browser_agent import StagehandBrowserAgent
from .llm_agent import LLMAgent

# 为了兼容性，导出为 BrowserAgent
BrowserAgent = StagehandBrowserAgent

__all__ = ["BrowserAgent", "StagehandBrowserAgent", "LLMAgent"]

