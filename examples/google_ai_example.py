#!/usr/bin/env python3
"""
Google Generative AI 单独使用示例

这个示例展示了如何直接使用Google AI客户端。

使用前请确保:
1. 安装依赖: pip install -r requirements.txt
2. 设置API密钥: export GOOGLE_API_KEY="your-api-key"

运行方式:
    python examples/google_ai_example.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.google_ai import GoogleAIClient, GoogleAIProvider
from src.core.base import AIRequest, TaskType


async def example_direct_client():
    """使用GoogleAIClient直接调用"""
    print("\n" + "=" * 50)
    print("直接使用GoogleAIClient")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    result = await client.generate(
        prompt="用Python写一个hello world程序",
        temperature=0.7,
        max_output_tokens=256,
    )
    
    print(f"生成的内容:\n{result.text}")
    print(f"\n模型: {result.model}")
    print(f"Token使用: {result.total_tokens}")
    print(f"延迟: {result.latency_ms:.2f}ms")


async def example_chat():
    """使用聊天功能"""
    print("\n" + "=" * 50)
    print("使用聊天功能")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    messages = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！有什么可以帮助你的吗？"},
        {"role": "user", "content": "请解释什么是递归"},
    ]
    
    result = await client.chat(
        messages=messages,
        temperature=0.5,
    )
    
    print(f"回复:\n{result.text}")


async def example_with_system_instruction():
    """使用系统指令"""
    print("\n" + "=" * 50)
    print("使用系统指令")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    result = await client.generate(
        prompt="什么是机器学习？",
        system_instruction="你是一个儿童教育专家，用简单易懂的语言解释复杂概念。使用生动的比喻。",
        temperature=0.8,
    )
    
    print(f"回复:\n{result.text}")


async def example_streaming():
    """使用流式输出"""
    print("\n" + "=" * 50)
    print("使用流式输出")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    print("流式输出: ", end="", flush=True)
    async for chunk in client.generate_stream(
        prompt="写一首关于春天的短诗",
        temperature=0.9,
    ):
        print(chunk, end="", flush=True)
    print()


async def example_count_tokens():
    """统计Token数量"""
    print("\n" + "=" * 50)
    print("统计Token数量")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    text = "这是一段用于测试Token计数的文本。Python是一门优雅的编程语言。"
    token_count = await client.count_tokens(text)
    
    print(f"文本: {text}")
    print(f"Token数量: {token_count}")


async def example_list_models():
    """列出可用模型"""
    print("\n" + "=" * 50)
    print("列出可用模型")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    models = await client.list_models()
    
    print("可用的Google AI模型:")
    for model in models[:10]:
        print(f"  - {model}")
    if len(models) > 10:
        print(f"  ... 和其他 {len(models) - 10} 个模型")


async def example_using_provider():
    """使用Provider接口"""
    print("\n" + "=" * 50)
    print("使用GoogleAIProvider接口")
    print("=" * 50)
    
    async with GoogleAIProvider() as provider:
        request = AIRequest(
            prompt="解释什么是API",
            task_type=TaskType.TEXT_GENERATION,
            max_tokens=256,
            temperature=0.7,
        )
        
        response = await provider.generate(request)
        
        print(f"回复:\n{response.content}")
        print(f"\n模型: {response.model}")
        print(f"提供者: {response.provider.value}")
        if response.usage:
            print(f"Token使用: {response.usage.total_tokens}")


async def example_different_models():
    """使用不同的模型"""
    print("\n" + "=" * 50)
    print("使用不同的模型")
    print("=" * 50)
    
    client = GoogleAIClient()
    
    models_to_test = [
        "gemini-2.0-flash",
        "gemini-1.5-flash",
    ]
    
    prompt = "用一句话解释什么是神经网络"
    
    for model in models_to_test:
        try:
            result = await client.generate(
                prompt=prompt,
                model=model,
                max_output_tokens=100,
            )
            print(f"\n{model}:")
            print(f"  回复: {result.text[:100]}...")
            print(f"  延迟: {result.latency_ms:.2f}ms")
        except Exception as e:
            print(f"\n{model}: 错误 - {e}")


async def main():
    """运行所有示例"""
    print("=" * 50)
    print("Google Generative AI 使用示例")
    print("=" * 50)
    
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("\n错误: 未设置GOOGLE_API_KEY环境变量")
        print("请运行: export GOOGLE_API_KEY='your-api-key'")
        return
    
    examples = [
        example_direct_client,
        example_chat,
        example_with_system_instruction,
        example_streaming,
        example_count_tokens,
        example_list_models,
        example_using_provider,
        example_different_models,
    ]
    
    for example in examples:
        try:
            await example()
        except Exception as e:
            print(f"\n错误: {e}")
            continue


if __name__ == "__main__":
    asyncio.run(main())
