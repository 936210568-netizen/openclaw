#!/usr/bin/env python3
"""
Nano Banana Pro 本地AI推理示例

这个示例展示了如何使用Nano Banana Pro本地AI设备进行推理。

注意：
- 如果没有实际的Nano Banana Pro设备，将使用Mock模式
- Mock模式返回模拟响应，用于测试和开发

运行方式:
    python examples/local_ai_example.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.local_ai import NanoBananaProClient, LocalAIProvider, MockNanoBananaProClient
from src.core.base import AIRequest, TaskType


async def example_mock_client():
    """使用Mock客户端（无需实际设备）"""
    print("\n" + "=" * 50)
    print("使用Mock客户端")
    print("=" * 50)
    
    client = MockNanoBananaProClient()
    
    result = await client.generate(
        prompt="Hello, how are you?",
        model="llama-7b",
    )
    
    print(f"生成的内容: {result.text}")
    print(f"模型: {result.model}")
    print(f"Token使用: {result.tokens_used}")
    print(f"延迟: {result.latency_ms:.2f}ms")


async def example_health_check():
    """检查设备健康状态"""
    print("\n" + "=" * 50)
    print("检查设备健康状态")
    print("=" * 50)
    
    real_client = NanoBananaProClient(host="localhost", port=8080)
    is_healthy = await real_client.health_check()
    print(f"实际设备健康状态: {is_healthy}")
    
    mock_client = MockNanoBananaProClient()
    is_healthy = await mock_client.health_check()
    print(f"Mock设备健康状态: {is_healthy}")
    
    await real_client.close()


async def example_list_models():
    """列出可用模型"""
    print("\n" + "=" * 50)
    print("列出可用模型")
    print("=" * 50)
    
    client = MockNanoBananaProClient()
    
    models = await client.list_models()
    
    print("可用的本地模型:")
    for model in models:
        status = "已加载" if model.loaded else "未加载"
        print(f"  - {model.name} ({model.model_type}) [{status}]")
        if model.memory_usage_mb > 0:
            print(f"    内存使用: {model.memory_usage_mb:.0f}MB")


async def example_get_status():
    """获取设备状态"""
    print("\n" + "=" * 50)
    print("获取设备状态")
    print("=" * 50)
    
    client = MockNanoBananaProClient()
    
    status = await client.get_status()
    
    print("设备状态:")
    for key, value in status.items():
        print(f"  {key}: {value}")


async def example_chat():
    """使用聊天功能"""
    print("\n" + "=" * 50)
    print("使用聊天功能")
    print("=" * 50)
    
    client = MockNanoBananaProClient()
    
    messages = [
        {"role": "system", "content": "你是一个有帮助的助手。"},
        {"role": "user", "content": "什么是机器学习？"},
    ]
    
    result = await client.chat(
        messages=messages,
        model="llama-7b",
    )
    
    print(f"回复: {result.text}")


async def example_using_provider():
    """使用LocalAIProvider接口"""
    print("\n" + "=" * 50)
    print("使用LocalAIProvider接口")
    print("=" * 50)
    
    provider = LocalAIProvider(use_mock=True)
    await provider.initialize()
    
    request = AIRequest(
        prompt="写一个简单的Python函数",
        task_type=TaskType.CODE_GENERATION,
        max_tokens=256,
        temperature=0.7,
    )
    
    response = await provider.generate(request)
    
    print(f"回复: {response.content}")
    print(f"模型: {response.model}")
    print(f"提供者: {response.provider.value}")
    
    await provider.close()


async def example_streaming():
    """流式输出（Mock模式）"""
    print("\n" + "=" * 50)
    print("流式输出")
    print("=" * 50)
    
    client = MockNanoBananaProClient()
    
    print("流式输出: ", end="", flush=True)
    
    result = await client.generate(
        prompt="Tell me a story",
        max_tokens=50,
    )
    print(result.text)


async def example_real_device_connection():
    """尝试连接真实设备"""
    print("\n" + "=" * 50)
    print("尝试连接真实设备")
    print("=" * 50)
    
    host = os.environ.get("NANO_BANANA_HOST", "localhost")
    port = int(os.environ.get("NANO_BANANA_PORT", "8080"))
    
    print(f"尝试连接到 {host}:{port}...")
    
    client = NanoBananaProClient(host=host, port=port)
    
    is_healthy = await client.health_check()
    
    if is_healthy:
        print("成功连接到Nano Banana Pro!")
        
        models = await client.list_models()
        print(f"可用模型: {[m.name for m in models]}")
        
        result = await client.generate(
            prompt="Hello!",
            max_tokens=50,
        )
        print(f"测试响应: {result.text}")
    else:
        print("无法连接到设备，使用Mock模式")
        print("提示: 设置NANO_BANANA_HOST和NANO_BANANA_PORT环境变量来指定设备地址")
    
    await client.close()


async def example_provider_auto_fallback():
    """Provider自动回退到Mock模式"""
    print("\n" + "=" * 50)
    print("Provider自动回退")
    print("=" * 50)
    
    provider = LocalAIProvider()
    await provider.initialize()
    
    request = AIRequest(
        prompt="Test prompt",
        max_tokens=50,
    )
    
    response = await provider.generate(request)
    
    print(f"响应: {response.content}")
    print("说明: 如果无法连接到实际设备，Provider会自动回退到Mock模式")
    
    await provider.close()


async def main():
    """运行所有示例"""
    print("=" * 50)
    print("Nano Banana Pro 本地AI推理示例")
    print("=" * 50)
    
    examples = [
        example_mock_client,
        example_health_check,
        example_list_models,
        example_get_status,
        example_chat,
        example_using_provider,
        example_streaming,
        example_real_device_connection,
        example_provider_auto_fallback,
    ]
    
    for example in examples:
        try:
            await example()
        except Exception as e:
            print(f"\n错误: {e}")
            continue


if __name__ == "__main__":
    asyncio.run(main())
