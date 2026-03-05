"""OpenClaw Base Classes"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
import uuid


class ProviderType(str, Enum):
    """AI Provider Types"""
    GOOGLE = "google"
    LOCAL = "local"
    AUTO = "auto"


class TaskType(str, Enum):
    """AI Task Types"""
    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    MULTIMODAL = "multimodal"
    SPEECH_TO_TEXT = "speech_to_text"
    TRANSLATION = "translation"


@dataclass
class Message:
    """Chat message"""
    role: str
    content: str
    name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {"role": self.role, "content": self.content}
        if self.name:
            result["name"] = self.name
        return result


@dataclass
class AIRequest:
    """AI Request Object"""
    prompt: Optional[str] = None
    messages: Optional[List[Message]] = None
    model: Optional[str] = None
    task_type: TaskType = TaskType.TEXT_GENERATION
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None
    stop_sequences: Optional[List[str]] = None
    stream: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def __post_init__(self):
        if self.prompt is None and self.messages is None:
            raise ValueError("Either 'prompt' or 'messages' must be provided")
        
        if isinstance(self.messages, list):
            self.messages = [
                Message(**m) if isinstance(m, dict) else m 
                for m in self.messages
            ]


@dataclass
class TokenUsage:
    """Token usage information"""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    
    def __add__(self, other: "TokenUsage") -> "TokenUsage":
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
        )


@dataclass
class AIResponse:
    """AI Response Object"""
    content: str
    model: str
    provider: ProviderType
    usage: Optional[TokenUsage] = None
    finish_reason: Optional[str] = None
    request_id: str = ""
    response_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.now)
    latency_ms: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    raw_response: Optional[Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model": self.model,
            "provider": self.provider.value,
            "usage": {
                "prompt_tokens": self.usage.prompt_tokens if self.usage else 0,
                "completion_tokens": self.usage.completion_tokens if self.usage else 0,
                "total_tokens": self.usage.total_tokens if self.usage else 0,
            },
            "finish_reason": self.finish_reason,
            "request_id": self.request_id,
            "response_id": self.response_id,
            "created_at": self.created_at.isoformat(),
            "latency_ms": self.latency_ms,
            "metadata": self.metadata,
        }


class AIProvider(ABC):
    """Abstract base class for AI providers"""
    
    def __init__(self, name: str, provider_type: ProviderType):
        self.name = name
        self.provider_type = provider_type
        self._initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the provider"""
        pass
    
    @abstractmethod
    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate a response"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is healthy"""
        pass
    
    @abstractmethod
    async def list_models(self) -> List[str]:
        """List available models"""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Cleanup resources"""
        pass
    
    @property
    def is_initialized(self) -> bool:
        return self._initialized
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


@dataclass
class ProviderStatus:
    """Provider status information"""
    provider_type: ProviderType
    is_available: bool
    latency_ms: Optional[float] = None
    error: Optional[str] = None
    last_check: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
