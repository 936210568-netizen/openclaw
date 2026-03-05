"""Local AI Provider Implementation - Nano Banana Pro"""

import time
from typing import List, Optional

from src.core.base import (
    AIProvider,
    AIRequest,
    AIResponse,
    ProviderType,
    TokenUsage,
)
from src.core.config import NanoBananaProConfig, get_config
from src.core.exceptions import InferenceError

from .client import NanoBananaProClient, MockNanoBananaProClient


class LocalAIProvider(AIProvider):
    """Local AI Provider using Nano Banana Pro"""
    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        config: Optional[NanoBananaProConfig] = None,
        use_mock: bool = False,
    ):
        super().__init__(name="Local AI (Nano Banana Pro)", provider_type=ProviderType.LOCAL)
        self._host = host
        self._port = port
        self._config = config
        self._use_mock = use_mock
        self._client: Optional[NanoBananaProClient] = None
    
    async def initialize(self) -> None:
        """Initialize the local AI provider"""
        if self._initialized:
            return
        
        config = self._config or get_config().nano_banana_pro
        
        if self._use_mock:
            self._client = MockNanoBananaProClient(
                host=self._host,
                port=self._port,
                config=config,
            )
        else:
            self._client = NanoBananaProClient(
                host=self._host,
                port=self._port,
                config=config,
            )
        
        is_healthy = await self._client.health_check()
        if not is_healthy and not self._use_mock:
            self._client = MockNanoBananaProClient(
                host=self._host,
                port=self._port,
                config=config,
            )
        
        self._initialized = True
    
    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate a response using local AI"""
        if not self._initialized or self._client is None:
            await self.initialize()
        
        start_time = time.time()
        
        if request.messages:
            messages = [
                {"role": msg.role, "content": msg.content}
                for msg in request.messages
            ]
            result = await self._client.chat(
                messages=messages,
                model=request.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            )
        else:
            result = await self._client.generate(
                prompt=request.prompt or "",
                model=request.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                stop_sequences=request.stop_sequences,
            )
        
        latency_ms = (time.time() - start_time) * 1000
        
        return AIResponse(
            content=result.text,
            model=result.model,
            provider=ProviderType.LOCAL,
            usage=TokenUsage(
                prompt_tokens=0,
                completion_tokens=result.tokens_used,
                total_tokens=result.tokens_used,
            ),
            finish_reason=result.finish_reason,
            request_id=request.request_id,
            latency_ms=latency_ms,
        )
    
    async def health_check(self) -> bool:
        """Check if local AI is healthy"""
        if not self._initialized or self._client is None:
            try:
                await self.initialize()
            except Exception:
                return False
        
        return await self._client.health_check()
    
    async def list_models(self) -> List[str]:
        """List available local models"""
        if not self._initialized or self._client is None:
            await self.initialize()
        
        models = await self._client.list_models()
        return [m.name for m in models]
    
    async def get_status(self) -> dict:
        """Get device status"""
        if not self._initialized or self._client is None:
            await self.initialize()
        
        return await self._client.get_status()
    
    async def close(self) -> None:
        """Cleanup resources"""
        if self._client:
            await self._client.close()
        self._client = None
        self._initialized = False
