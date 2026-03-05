#!/usr/bin/env python3
"""
AI编排器使用示例

这个示例展示了如何使用AI编排器实现智能路由和故障转移。

运行方式:
    python examples/orchestrator_example.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.ai_orchestrator import AIOrchestrator, RoutingStrategy
from src.core.base import TaskType, ProviderType


async def example_auto_routing():
    """自动路由示例"""
    print("\n" + "=" * 50)
    print("自动路由示例")
    print("=" * 50)
    
    async with AIOrchestrator(strategy=RoutingStrategy.AUTO) as orchestrator:
        response = await orchestrator.generate(
            prompt="什么是人工智能？",
            task_type=TaskType.TEXT_GENERATION,
        )
        
        print(f"回复: {response.content[:200]}...")
        print(f"选择的提供者: {response.provider.value}")


async def example_cost_optimized():
    """成本优化策略示例"""
    print("\n" + "=" * 50)
    print("成本优化策略示例")
    print("=" * 50)
    
    async with AIOrchestrator(strategy=RoutingStrategy.COST_OPTIMIZED) as orchestrator:
        response = await orchestrator.generate(
            prompt="Hello world in Python",
            task_type=TaskType.CODE_GENERATION,
        )
        
        print(f"回复: {response.content[:200]}...")
        print(f"选择的提供者: {response.provider.value}")
        print("说明: 成本优化策略优先使用本地推理")


async def example_quality_optimized():
    """质量优化策略示例"""
    print("\n" + "=" * 50)
    print("质量优化策略示例")
    print("=" * 50)
    
    async with AIOrchestrator(strategy=RoutingStrategy.QUALITY_OPTIMIZED) as orchestrator:
        response = await orchestrator.generate(
            prompt="解释量子计算的基本原理",
            task_type=TaskType.TEXT_GENERATION,
        )
        
        print(f"回复: {response.content[:200]}...")
        print(f"选择的提供者: {response.provider.value}")
        print("说明: 质量优化策略优先使用云端API")


async def example_failover():
    """故障转移示例"""
    print("\n" + "=" * 50)
    print("故障转移示例")
    print("=" * 50)
    
    orchestrator = AIOrchestrator(
        strategy=RoutingStrategy.LOCAL_FIRST,
        enable_failover=True,
    )
    await orchestrator.initialize()
    
    try:
        response = await orchestrator.generate(
            prompt="Test failover",
            task_type=TaskType.TEXT_GENERATION,
        )
        
        print(f"回复: {response.content[:100]}...")
        print(f"最终使用的提供者: {response.provider.value}")
        print("说明: 如果本地提供者失败，会自动转移到云端")
    finally:
        await orchestrator.close()


async def example_force_provider():
    """强制使用特定提供者"""
    print("\n" + "=" * 50)
    print("强制使用特定提供者")
    print("=" * 50)
    
    async with AIOrchestrator() as orchestrator:
        response = await orchestrator.generate(
            prompt="写一首诗",
            task_type=TaskType.TEXT_GENERATION,
            provider=ProviderType.GOOGLE,
        )
        
        print(f"回复: {response.content[:200]}...")
        print(f"使用的提供者: {response.provider.value}")


async def example_chat():
    """聊天示例"""
    print("\n" + "=" * 50)
    print("聊天示例")
    print("=" * 50)
    
    async with AIOrchestrator() as orchestrator:
        messages = [
            {"role": "system", "content": "你是一个友好的助手。"},
            {"role": "user", "content": "你好！"},
            {"role": "assistant", "content": "你好！有什么可以帮助你的吗？"},
            {"role": "user", "content": "今天天气怎么样？"},
        ]
        
        response = await orchestrator.chat(messages=messages)
        
        print(f"回复: {response.content}")


async def example_code_generation():
    """代码生成示例"""
    print("\n" + "=" * 50)
    print("代码生成示例")
    print("=" * 50)
    
    async with AIOrchestrator() as orchestrator:
        response = await orchestrator.generate_code(
            prompt="一个简单的HTTP服务器",
            language="python",
        )
        
        print(f"生成的代码:\n{response.content[:500]}...")


async def example_status():
    """获取状态示例"""
    print("\n" + "=" * 50)
    print("获取状态示例")
    print("=" * 50)
    
    async with AIOrchestrator() as orchestrator:
        status = await orchestrator.get_status()
        
        print("编排器状态:")
        print(f"  已初始化: {status['initialized']}")
        print(f"  路由策略: {status['routing_strategy']}")
        
        print("\n提供者状态:")
        for provider, info in status['providers'].items():
            print(f"  {provider}:")
            print(f"    可用: {info['available']}")
            if info['latency_ms']:
                print(f"    延迟: {info['latency_ms']:.2f}ms")
        
        print("\n性能指标:")
        for provider, metrics in status['metrics'].items():
            print(f"  {provider}:")
            print(f"    请求数: {metrics['total_requests']}")
            print(f"    成功率: {metrics['success_rate']:.2%}")


async def example_list_models():
    """列出所有可用模型"""
    print("\n" + "=" * 50)
    print("列出所有可用模型")
    print("=" * 50)
    
    async with AIOrchestrator() as orchestrator:
        models = await orchestrator.list_models()
        
        for provider, model_list in models.items():
            print(f"\n{provider}:")
            for model in model_list[:5]:
                print(f"  - {model}")
            if len(model_list) > 5:
                print(f"  ... 和其他 {len(model_list) - 5} 个模型")


async def example_multiple_requests():
    """并发请求示例"""
    print("\n" + "=" * 50)
    print("并发请求示例")
    print("=" * 50)
    
    async with AIOrchestrator() as orchestrator:
        prompts = [
            "什么是Python？",
            "什么是JavaScript？",
            "什么是Rust？",
        ]
        
        tasks = [
            orchestrator.generate(
                prompt=prompt,
                task_type=TaskType.TEXT_GENERATION,
                max_tokens=50,
            )
            for prompt in prompts
        ]
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        for prompt, response in zip(prompts, responses):
            if isinstance(response, Exception):
                print(f"\n{prompt}: 错误 - {response}")
            else:
                print(f"\n{prompt}")
                print(f"  回复: {response.content[:100]}...")
                print(f"  提供者: {response.provider.value}")


async def main():
    """运行所有示例"""
    print("=" * 50)
    print("AI编排器使用示例")
    print("=" * 50)
    
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("\n警告: 未设置GOOGLE_API_KEY环境变量")
        print("部分示例可能无法正常运行")
    
    examples = [
        example_status,
        example_list_models,
        example_auto_routing,
        example_cost_optimized,
        example_quality_optimized,
        example_failover,
        example_force_provider,
        example_chat,
        example_code_generation,
        example_multiple_requests,
    ]
    
    for example in examples:
        try:
            await example()
        except Exception as e:
            print(f"\n错误: {e}")
            import traceback
            traceback.print_exc()
            continue


if __name__ == "__main__":
    asyncio.run(main())
