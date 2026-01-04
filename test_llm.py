#!/usr/bin/env python3
"""测试 LLM 模型调用"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
import sys
from pathlib import Path

# 直接导入，避免通过 __init__.py（可能依赖 stagehand）
sys.path.insert(0, str(Path(__file__).parent / "agents"))
from llm_agent import LLMAgent

from config.settings import settings


async def test_dns_resolution():
    """测试 DNS 解析"""
    import socket
    
    logger.info("=" * 80)
    logger.info("🔍 测试 DNS 解析")
    logger.info("=" * 80)
    
    host = "api.sijilow.com"
    try:
        ip = socket.gethostbyname(host)
        logger.info(f"✅ DNS 解析成功: {host} -> {ip}")
        return True
    except socket.gaierror as e:
        logger.error(f"❌ DNS 解析失败: {host}")
        logger.error(f"   错误: {e}")
        return False


async def test_network_connection():
    """测试网络连接"""
    import socket
    
    logger.info("=" * 80)
    logger.info("🌐 测试网络连接")
    logger.info("=" * 80)
    
    host = "api.sijilow.com"
    port = 443
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            logger.info(f"✅ 网络连接成功: {host}:{port}")
            return True
        else:
            logger.error(f"❌ 网络连接失败: {host}:{port} (错误码: {result})")
            return False
    except Exception as e:
        logger.error(f"❌ 网络连接测试异常: {e}")
        return False


async def test_llm_basic():
    """测试基本 LLM 调用"""
    logger.info("=" * 80)
    logger.info("🤖 测试 LLM 基本调用")
    logger.info("=" * 80)
    
    try:
        # 检查配置
        logger.info(f"API URL: {settings.siji_api_url}")
        logger.info(f"Model: {settings.siji_model}")
        logger.info(f"API Key: {settings.siji_api_key[:10]}...{settings.siji_api_key[-5:] if len(settings.siji_api_key) > 15 else ''}")
        
        # 创建 LLM Agent
        logger.info("创建 LLM Agent...")
        llm = LLMAgent()
        
        # 测试简单消息
        messages = [
            {
                "role": "user",
                "content": "请回复'测试成功'，证明API调用正常。"
            }
        ]
        
        logger.info("发送测试请求...")
        response = await llm.chat(messages, temperature=0.7, max_tokens=50)
        
        logger.info("=" * 80)
        logger.info("✅ LLM 调用成功！")
        logger.info("=" * 80)
        logger.info(f"响应内容: {response}")
        logger.info("=" * 80)
        
        return True
        
    except Exception as e:
        logger.error("=" * 80)
        logger.error("❌ LLM 调用失败")
        logger.error("=" * 80)
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {str(e)}")
        
        # 打印详细错误信息
        import traceback
        logger.error("=" * 80)
        logger.error("详细堆栈信息:")
        logger.error("=" * 80)
        logger.error(traceback.format_exc())
        logger.error("=" * 80)
        
        return False


async def test_llm_parse_intent():
    """测试 LLM 意图解析功能"""
    logger.info("=" * 80)
    logger.info("🎯 测试 LLM 意图解析")
    logger.info("=" * 80)
    
    try:
        llm = LLMAgent()
        
        query = "我想找 广州AI 全栈开发的工作"
        logger.info(f"测试查询: {query}")
        
        result = await llm.parse_search_intent(query)
        
        logger.info("=" * 80)
        logger.info("✅ 意图解析成功！")
        logger.info("=" * 80)
        logger.info(f"解析结果: {result}")
        logger.info("=" * 80)
        
        return True
        
    except Exception as e:
        logger.error("=" * 80)
        logger.error("❌ 意图解析失败")
        logger.error("=" * 80)
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {str(e)}")
        
        import traceback
        logger.error("=" * 80)
        logger.error("详细堆栈信息:")
        logger.error("=" * 80)
        logger.error(traceback.format_exc())
        logger.error("=" * 80)
        
        return False


async def main():
    """主测试函数"""
    logger.info("")
    logger.info("=" * 80)
    logger.info("🚀 开始 LLM 模型调用测试")
    logger.info("=" * 80)
    logger.info("")
    
    # 检查环境变量
    logger.info("📋 检查环境变量...")
    logger.info(f"   HTTP_PROXY: {os.environ.get('HTTP_PROXY', '未设置')}")
    logger.info(f"   HTTPS_PROXY: {os.environ.get('HTTPS_PROXY', '未设置')}")
    logger.info(f"   ALL_PROXY: {os.environ.get('ALL_PROXY', '未设置')}")
    logger.info("")
    
    results = {}
    
    # 测试 1: DNS 解析
    results["DNS解析"] = await test_dns_resolution()
    logger.info("")
    
    # 测试 2: 网络连接
    results["网络连接"] = await test_network_connection()
    logger.info("")
    
    # 如果 DNS 和网络连接都失败，不继续测试 LLM
    if not results["DNS解析"] or not results["网络连接"]:
        logger.error("=" * 80)
        logger.error("⚠️  DNS 解析或网络连接失败，无法继续测试 LLM 调用")
        logger.error("=" * 80)
        logger.error("")
        logger.error("可能的解决方案：")
        logger.error("1. 检查网络连接是否正常")
        logger.error("2. 检查 DNS 服务器配置")
        logger.error("3. 如果使用代理，确保代理服务正常运行")
        logger.error("4. 检查防火墙设置")
        logger.error("")
        return
    
    # 测试 3: 基本 LLM 调用
    results["基本调用"] = await test_llm_basic()
    logger.info("")
    
    # 测试 4: 意图解析
    if results["基本调用"]:
        results["意图解析"] = await test_llm_parse_intent()
    else:
        logger.warning("⚠️  基本调用失败，跳过意图解析测试")
        results["意图解析"] = False
    logger.info("")
    
    # 总结
    logger.info("=" * 80)
    logger.info("📊 测试结果总结")
    logger.info("=" * 80)
    for test_name, success in results.items():
        status = "✅ 通过" if success else "❌ 失败"
        logger.info(f"   {test_name}: {status}")
    logger.info("=" * 80)
    logger.info("")
    
    # 返回总体结果
    all_passed = all(results.values())
    if all_passed:
        logger.info("🎉 所有测试通过！")
        sys.exit(0)
    else:
        logger.error("❌ 部分测试失败，请检查上述错误信息")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

