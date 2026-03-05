"""Tests for Local AI (Nano Banana Pro)"""

import pytest

from skills.local_ai import NanoBananaProClient, LocalAIProvider
from skills.local_ai.client import MockNanoBananaProClient, ModelInfo
from src.core.base import AIRequest, ProviderType


class TestMockNanoBananaProClient:
    """Tests for MockNanoBananaProClient"""
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        client = MockNanoBananaProClient()
        
        result = await client.health_check()
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_get_status(self):
        client = MockNanoBananaProClient()
        
        status = await client.get_status()
        
        assert status["status"] == "mock"
        assert "loaded_models" in status
    
    @pytest.mark.asyncio
    async def test_list_models(self):
        client = MockNanoBananaProClient()
        
        models = await client.list_models()
        
        assert len(models) > 0
        assert all(isinstance(m, ModelInfo) for m in models)
        assert any(m.name == "llama-7b" for m in models)
    
    @pytest.mark.asyncio
    async def test_generate(self):
        client = MockNanoBananaProClient()
        
        result = await client.generate(
            prompt="Hello",
            model="llama-7b",
            max_tokens=50,
        )
        
        assert result.text is not None
        assert result.model == "llama-7b"
        assert result.latency_ms > 0
    
    @pytest.mark.asyncio
    async def test_chat(self):
        client = MockNanoBananaProClient()
        
        messages = [
            {"role": "user", "content": "Hello"},
        ]
        
        result = await client.chat(messages=messages, model="llama-7b")
        
        assert result.text is not None


class TestLocalAIProvider:
    """Tests for LocalAIProvider"""
    
    @pytest.mark.asyncio
    async def test_initialize_with_mock(self):
        provider = LocalAIProvider(use_mock=True)
        
        await provider.initialize()
        
        assert provider.is_initialized
        
        await provider.close()
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        provider = LocalAIProvider(use_mock=True)
        await provider.initialize()
        
        is_healthy = await provider.health_check()
        
        assert is_healthy is True
        
        await provider.close()
    
    @pytest.mark.asyncio
    async def test_list_models(self):
        provider = LocalAIProvider(use_mock=True)
        await provider.initialize()
        
        models = await provider.list_models()
        
        assert len(models) > 0
        assert "llama-7b" in models
        
        await provider.close()
    
    @pytest.mark.asyncio
    async def test_generate(self):
        provider = LocalAIProvider(use_mock=True)
        await provider.initialize()
        
        request = AIRequest(
            prompt="Test prompt",
            max_tokens=50,
        )
        
        response = await provider.generate(request)
        
        assert response.content is not None
        assert response.provider == ProviderType.LOCAL
        
        await provider.close()
    
    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with LocalAIProvider(use_mock=True) as provider:
            assert provider.is_initialized
            
            models = await provider.list_models()
            assert len(models) > 0


class TestModelInfo:
    """Tests for ModelInfo"""
    
    def test_create_model_info(self):
        info = ModelInfo(
            name="test-model",
            path="/models/test",
            model_type="text-generation",
            loaded=True,
            memory_usage_mb=4096.0,
            parameters=7000000000,
        )
        
        assert info.name == "test-model"
        assert info.loaded is True
        assert info.memory_usage_mb == 4096.0
