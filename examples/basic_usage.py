#!/usr/bin/env python3
"""
OpenClaw AI 基础使用示例

这个示例展示了如何使用OpenClaw AI服务进行基本的AI操作。

使用前请确保:
1. 安装依赖: pip install -r requirements.txt
2. 设置API密钥: export GOOGLE_API_KEY="your-api-key"

运行方式:
    python examples/basic_usage.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.api.service import AIService, create_ai_service
from src.core.base import ProviderType


async def example_chat():
    """示例1: 基础对话"""
    print("\n" + "=" * 50)
    print("示例1: 基础对话")
    print("=" * 50)
    
    async with AIService() as ai:
        response = await ai.chat("你好！请用中文简单介绍一下你自己。")
        
        print(f"回复: {response.content}")
        print(f"模型: {response.model}")
        print(f"提供者: {response.provider.value}")
        print(f"延迟: {response.latency_ms:.2f}ms")
        if response.usage:
            print(f"Token使用: {response.usage.total_tokens}")


async def example_chat_with_system_prompt():
    """示例2: 带系统提示的对话"""
    print("\n" + "=" * 50)
    print("示例2: 带系统提示的对话")
    print("=" * 50)
    
    async with AIService() as ai:
        response = await ai.chat(
            message="请推荐三本Python入门书籍",
            system_prompt="你是一个专业的编程教育顾问，回答简洁有条理。",
            temperature=0.5,
        )
        
        print(f"回复:\n{response.content}")


async def example_code_generation():
    """示例3: 代码生成"""
    print("\n" + "=" * 50)
    print("示例3: 代码生成")
    print("=" * 50)
    
    async with AIService() as ai:
        response = await ai.generate_code(
            description="写一个函数，计算斐波那契数列的第n项",
            language="python",
        )
        
        print(f"生成的代码:\n{response.content}")


async def example_completion():
    """示例4: 文本补全"""
    print("\n" + "=" * 50)
    print("示例4: 文本补全")
    print("=" * 50)
    
    async with AIService() as ai:
        response = await ai.complete(
            prompt="Python是一门",
            max_tokens=100,
        )
        
        print(f"补全结果: Python是一门{response.content}")


async def example_translation():
    """示例5: 翻译"""
    print("\n" + "=" * 50)
    print("示例5: 翻译")
    print("=" * 50)
    
    async with AIService() as ai:
        response = await ai.translate(
            text="Artificial intelligence is transforming the world.",
            target_language="中文",
            source_language="英文",
        )
        
        print(f"翻译结果: {response.content}")


async def example_summarization():
    """示例6: 文本摘要"""
    print("\n" + "=" * 50)
    print("示例6: 文本摘要")
    print("=" * 50)
    
    long_text = """
    人工智能（AI）是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。
    这些任务包括学习、推理、问题解决、感知和语言理解。AI技术已经在多个领域产生了深远的影响，
    包括医疗保健、金融、交通和教育。机器学习是AI的一个重要子领域，它使计算机能够从数据中学习，
    而无需明确编程。深度学习是机器学习的一种形式，使用多层神经网络来分析数据。
    近年来，大型语言模型（LLM）的发展标志着AI能力的重大飞跃，这些模型能够生成人类级别的文本、
    理解复杂的指令，并执行各种语言相关的任务。
    """
    
    async with AIService() as ai:
        response = await ai.summarize(
            text=long_text,
            max_length=50,
        )
        
        print(f"摘要: {response.content}")


async def example_multi_turn_chat():
    """示例7: 多轮对话"""
    print("\n" + "=" * 50)
    print("示例7: 多轮对话")
    print("=" * 50)
    
    messages = [
        {"role": "user", "content": "我正在学习Python"},
        {"role": "assistant", "content": "太棒了！Python是一门很好的入门语言。你有什么问题吗？"},
        {"role": "user", "content": "列表和元组有什么区别？"},
    ]
    
    async with AIService() as ai:
        response = await ai.chat(messages)
        
        print(f"回复: {response.content}")


async def example_force_provider():
    """示例8: 强制使用特定提供者"""
    print("\n" + "=" * 50)
    print("示例8: 强制使用Google AI")
    print("=" * 50)
    
    async with AIService() as ai:
        response = await ai.chat(
            message="用一句话描述机器学习",
            provider=ProviderType.GOOGLE,
        )
        
        print(f"回复: {response.content}")
        print(f"提供者: {response.provider.value}")


async def example_check_status():
    """示例9: 检查服务状态"""
    print("\n" + "=" * 50)
    print("示例9: 检查服务状态")
    print("=" * 50)
    
    async with AIService() as ai:
        status = await ai.get_status()
        
        print("服务状态:")
        print(f"  已初始化: {status['initialized']}")
        print("\n提供者状态:")
        for provider, info in status['providers'].items():
            print(f"  {provider}:")
            print(f"    可用: {info['available']}")
            print(f"    延迟: {info['latency_ms']:.2f}ms" if info['latency_ms'] else "    延迟: N/A")


async def example_list_models():
    """示例10: 列出可用模型"""
    print("\n" + "=" * 50)
    print("示例10: 列出可用模型")
    print("=" * 50)
    
    async with AIService() as ai:
        models = await ai.list_models()
        
        for provider, model_list in models.items():
            print(f"\n{provider}:")
            for model in model_list[:5]:
                print(f"  - {model}")
            if len(model_list) > 5:
                print(f"  ... 和其他 {len(model_list) - 5} 个模型")


async def main():
    """运行所有示例"""
    print("=" * 50)
    print("OpenClaw AI 使用示例")
    print("=" * 50)
    
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("\n警告: 未设置GOOGLE_API_KEY环境变量")
        print("请运行: export GOOGLE_API_KEY='your-api-key'")
        print("\n将跳过需要API调用的示例...")
        
        async with AIService() as ai:
            status = await ai.get_status()
            print(f"\n服务状态: {status}")
        return
    
    examples = [
        example_chat,
        example_chat_with_system_prompt,
        example_code_generation,
        example_completion,
        example_translation,
        example_summarization,
        example_multi_turn_chat,
        example_force_provider,
        example_check_status,
        example_list_models,
    ]
    
    for example in examples:
        try:
            await example()
        except Exception as e:
            print(f"\n错误: {e}")
            continue


if __name__ == "__main__":
    asyncio.run(main())
