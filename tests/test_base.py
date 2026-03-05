"""Tests for base classes"""

import pytest
from datetime import datetime

from src.core.base import (
    AIRequest,
    AIResponse,
    Message,
    TokenUsage,
    ProviderType,
    TaskType,
)


class TestMessage:
    """Tests for Message class"""
    
    def test_create_message(self):
        msg = Message(role="user", content="Hello")
        
        assert msg.role == "user"
        assert msg.content == "Hello"
        assert msg.name is None
    
    def test_message_with_name(self):
        msg = Message(role="user", content="Hello", name="Alice")
        
        assert msg.name == "Alice"
    
    def test_to_dict(self):
        msg = Message(role="assistant", content="Hi there")
        
        result = msg.to_dict()
        
        assert result == {"role": "assistant", "content": "Hi there"}
    
    def test_to_dict_with_name(self):
        msg = Message(role="user", content="Hello", name="Bob")
        
        result = msg.to_dict()
        
        assert result == {"role": "user", "content": "Hello", "name": "Bob"}


class TestTokenUsage:
    """Tests for TokenUsage class"""
    
    def test_default_values(self):
        usage = TokenUsage()
        
        assert usage.prompt_tokens == 0
        assert usage.completion_tokens == 0
        assert usage.total_tokens == 0
    
    def test_custom_values(self):
        usage = TokenUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30)
        
        assert usage.prompt_tokens == 10
        assert usage.completion_tokens == 20
        assert usage.total_tokens == 30
    
    def test_addition(self):
        usage1 = TokenUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30)
        usage2 = TokenUsage(prompt_tokens=5, completion_tokens=10, total_tokens=15)
        
        result = usage1 + usage2
        
        assert result.prompt_tokens == 15
        assert result.completion_tokens == 30
        assert result.total_tokens == 45


class TestAIRequest:
    """Tests for AIRequest class"""
    
    def test_create_with_prompt(self):
        request = AIRequest(prompt="Hello")
        
        assert request.prompt == "Hello"
        assert request.messages is None
        assert request.task_type == TaskType.TEXT_GENERATION
        assert request.stream is False
    
    def test_create_with_messages(self):
        messages = [{"role": "user", "content": "Hello"}]
        request = AIRequest(messages=messages)
        
        assert request.prompt is None
        assert len(request.messages) == 1
        assert isinstance(request.messages[0], Message)
    
    def test_create_requires_prompt_or_messages(self):
        with pytest.raises(ValueError):
            AIRequest()
    
    def test_request_id_generated(self):
        request = AIRequest(prompt="Test")
        
        assert request.request_id is not None
        assert len(request.request_id) > 0
    
    def test_custom_task_type(self):
        request = AIRequest(
            prompt="Write code",
            task_type=TaskType.CODE_GENERATION,
        )
        
        assert request.task_type == TaskType.CODE_GENERATION


class TestAIResponse:
    """Tests for AIResponse class"""
    
    def test_create_response(self):
        response = AIResponse(
            content="Hello!",
            model="gemini-2.0-flash",
            provider=ProviderType.GOOGLE,
        )
        
        assert response.content == "Hello!"
        assert response.model == "gemini-2.0-flash"
        assert response.provider == ProviderType.GOOGLE
    
    def test_response_with_usage(self):
        usage = TokenUsage(prompt_tokens=5, completion_tokens=10, total_tokens=15)
        response = AIResponse(
            content="Response",
            model="model",
            provider=ProviderType.LOCAL,
            usage=usage,
        )
        
        assert response.usage.total_tokens == 15
    
    def test_to_dict(self):
        response = AIResponse(
            content="Test",
            model="test-model",
            provider=ProviderType.GOOGLE,
            finish_reason="stop",
        )
        
        result = response.to_dict()
        
        assert result["content"] == "Test"
        assert result["model"] == "test-model"
        assert result["provider"] == "google"
        assert result["finish_reason"] == "stop"
    
    def test_response_id_generated(self):
        response = AIResponse(
            content="Test",
            model="model",
            provider=ProviderType.GOOGLE,
        )
        
        assert response.response_id is not None
    
    def test_created_at(self):
        response = AIResponse(
            content="Test",
            model="model",
            provider=ProviderType.GOOGLE,
        )
        
        assert isinstance(response.created_at, datetime)


class TestProviderType:
    """Tests for ProviderType enum"""
    
    def test_provider_values(self):
        assert ProviderType.GOOGLE.value == "google"
        assert ProviderType.LOCAL.value == "local"
        assert ProviderType.AUTO.value == "auto"


class TestTaskType:
    """Tests for TaskType enum"""
    
    def test_task_type_values(self):
        assert TaskType.TEXT_GENERATION.value == "text_generation"
        assert TaskType.CODE_GENERATION.value == "code_generation"
        assert TaskType.CHAT.value == "chat"
        assert TaskType.MULTIMODAL.value == "multimodal"
