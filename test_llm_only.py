#!/usr/bin/env python3
"""仅测试 LLM 模型调用（不依赖 BOSS 配置）"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from dotenv import load_dotenv

# 仅加载 LLM 相关配置
load_dotenv()

# 检查必需的 LLM 配置
siji_api_key = os.getenv("SIJI_API_KEY", "").strip()
siji_model = os.getenv("SIJI_MODEL", "").strip()
siji_api_url = os.getenv("SIJI_API_URL", "https://api.sijilow.com/v1")

if not siji_api_key or not siji_model:
    print("")
    print("=" * 80)
    print("❌ LLM 配置缺失")
    print("=" * 80)
    print("")
    if not siji_api_key:
        print("❌ SIJI_API_KEY 未配置")
        print("   请在 .env 文件中填写 SIJI_API_KEY=your_api_key")
    if not siji_model:
        print("❌ SIJI_MODEL 未配置")
        print("   请在 .env 文件中填写 SIJI_MODEL=your_model_name")
    print("")
    print("=" * 80)
    sys.exit(1)

# 直接导入 LLM Agent（避免通过 config.settings）
# 注意：需要先设置环境变量，然后才能导入（因为 llm_agent 会导入 config.settings）
sys.path.insert(0, str(Path(__file__).parent / "agents"))

# 临时禁用配置验证，因为我们只测试 LLM
# 方法：在导入前修改 os.environ，设置临时的 BOSS 配置
if not os.getenv("BOSS_USERNAME"):
    os.environ["BOSS_USERNAME"] = "temp_for_llm_test"
if not os.getenv("BOSS_PASSWORD"):
    os.environ["BOSS_PASSWORD"] = "temp_for_llm_test"

from llm_agent import LLMAgent


async def test_llm():
    """测试 LLM 调用"""
    logger.info("=" * 80)
    logger.info("🤖 测试 LLM 模型调用")
    logger.info("=" * 80)
    
    try:
        # 创建 LLM Agent（使用环境变量中的配置）
        llm = LLMAgent(
            api_key=siji_api_key,
            api_url=siji_api_url,
            model=siji_model
        )
        
        # 测试简单消息
        messages = [
            {
                "role": "user",
                "content": "请回复'测试成功'，证明API调用正常。"
            }
        ]
        
        logger.info("发送测试请求...")
        response = await llm.chat(messages, temperature=0.7, max_tokens=50)
        
        logger.info("")
        logger.info("=" * 80)
        logger.info("✅ LLM 调用成功！")
        logger.info("=" * 80)
        logger.info(f"响应内容: {response}")
        logger.info("=" * 80)
        
        await llm.close()
        return True
        
    except Exception as e:
        logger.error("")
        logger.error("=" * 80)
        logger.error("❌ LLM 调用失败")
        logger.error("=" * 80)
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {str(e)}")
        
        import traceback
        logger.error("")
        logger.error("详细堆栈信息:")
        logger.error(traceback.format_exc())
        logger.error("")
        logger.error("=" * 80)
        
        return False


async def main():
    """主函数"""
    logger.info("")
    logger.info("🚀 开始 LLM 模型调用测试（仅 LLM）")
    logger.info("")
    
    success = await test_llm()
    
    if success:
        logger.info("")
        logger.info("🎉 测试通过！")
        sys.exit(0)
    else:
        logger.error("")
        logger.error("❌ 测试失败，请检查上述错误信息")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

