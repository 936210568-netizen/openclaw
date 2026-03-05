"""Google AI Provider Implementation"""

import time
from typing import List, Optional

from src.core.base import (
    AIProvider,
    AIRequest,
    AIResponse,
    ProviderType,
    TokenUsage,
    TaskType,
)
from src.core.config import GoogleAIConfig, get_config
from src.core.exceptions import APIError

from .client import GoogleAIClient


class GoogleAIProvider(AIProvider):
    """Google AI Provider for OpenClaw"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        config: Optional[GoogleAIConfig] = None,
    ):
        super().__init__(name="Google AI", provider_type=ProviderType.GOOGLE)
        self._api_key = api_key
        self._config = config
        self._client: Optional[GoogleAIClient] = None
    
    async def initialize(self) -> None:
        """Initialize the Google AI provider"""
        if self._initialized:
            return
        
        config = self._config or get_config().google_ai
        self._client = GoogleAIClient(
            api_key=self._api_key,
            config=config,
        )
        self._initialized = True
    
    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate a response using Google AI"""
        if not self._initialized or self._client is None:
            await self.initialize()
        
        start_time = time.time()
        
        if request.messages:
            messages = [
                {"role": msg.role, "content": msg.content}
                for msg in request.messages
            ]
            
            system_instruction = None
            if messages and messages[0]["role"] == "system":
                system_instruction = messages[0]["content"]
                messages = messages[1:]
            
            result = await self._client.chat(
                messages=messages,
                model=request.model,
                temperature=request.temperature,
                top_p=request.top_p,
                top_k=request.top_k,
                max_output_tokens=request.max_tokens,
                system_instruction=system_instruction,
            )
        else:
            result = await self._client.generate(
                prompt=request.prompt or "",
                model=request.model,
                temperature=request.temperature,
                top_p=request.top_p,
                top_k=request.top_k,
                max_output_tokens=request.max_tokens,
                stop_sequences=request.stop_sequences,
            )
        
        latency_ms = (time.time() - start_time) * 1000
        
        return AIResponse(
            content=result.text,
            model=result.model,
            provider=ProviderType.GOOGLE,
            usage=TokenUsage(
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                total_tokens=result.total_tokens,
            ),
            finish_reason=result.finish_reason,
            request_id=request.request_id,
            latency_ms=latency_ms,
        )
    
    async def health_check(self) -> bool:
        """Check if Google AI is healthy"""
        if not self._initialized or self._client is None:
            try:
                await self.initialize()
            except Exception:
                return False
        
        try:
            models = await self._client.list_models()
            return len(models) > 0
        except Exception:
            return False
    
    async def list_models(self) -> List[str]:
        """List available Google AI models"""
        if not self._initialized or self._client is None:
            await self.initialize()
        
        return await self._client.list_models()
    
    async def close(self) -> None:
        """Cleanup resources"""
        self._client = None
        self._initialized = False
