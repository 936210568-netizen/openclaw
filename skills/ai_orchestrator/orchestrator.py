"""AI Orchestrator - Unified AI Service Management"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, AsyncIterator, Any

from src.core.base import (
    AIProvider,
    AIRequest,
    AIResponse,
    ProviderType,
    ProviderStatus,
    TaskType,
)
from src.core.config import get_config, Config
from src.core.exceptions import (
    OpenClawError,
    APIError,
    ConnectionError as ClawConnectionError,
)

from skills.google_ai import GoogleAIProvider
from skills.local_ai import LocalAIProvider

from .router import AIRouter, RoutingStrategy


class AIOrchestrator:
    """
    AI Orchestrator - Unified interface for multiple AI providers
    
    Features:
    - Automatic provider selection based on task type
    - Failover and retry logic
    - Load balancing
    - Performance monitoring
    - Unified configuration management
    """
    
    def __init__(
        self,
        config: Optional[Config] = None,
        strategy: RoutingStrategy = RoutingStrategy.AUTO,
        enable_failover: bool = True,
        enable_monitoring: bool = True,
    ):
        self.config = config or get_config()
        self.router = AIRouter(strategy=strategy)
        self.enable_failover = enable_failover
        self.enable_monitoring = enable_monitoring
        
        self._providers: Dict[ProviderType, AIProvider] = {}
        self._provider_status: Dict[ProviderType, ProviderStatus] = {}
        self._initialized = False
        
        self._request_history: List[Dict[str, Any]] = []
        self._max_history_size = 1000
    
    async def initialize(self) -> None:
        """Initialize all providers"""
        if self._initialized:
            return
        
        google_provider = GoogleAIProvider(
            config=self.config.google_ai,
        )
        self._providers[ProviderType.GOOGLE] = google_provider
        
        local_provider = LocalAIProvider(
            config=self.config.nano_banana_pro,
        )
        self._providers[ProviderType.LOCAL] = local_provider
        
        await self._update_all_status()
        self._initialized = True
    
    async def _update_all_status(self) -> None:
        """Update status of all providers"""
        tasks = []
        for provider_type, provider in self._providers.items():
            tasks.append(self._check_provider_status(provider_type, provider))
        
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _check_provider_status(
        self,
        provider_type: ProviderType,
        provider: AIProvider,
    ) -> None:
        """Check and update a single provider's status"""
        start_time = time.time()
        try:
            is_healthy = await provider.health_check()
            latency_ms = (time.time() - start_time) * 1000
            
            self._provider_status[provider_type] = ProviderStatus(
                provider_type=provider_type,
                is_available=is_healthy,
                latency_ms=latency_ms,
                last_check=datetime.now(),
            )
        except Exception as e:
            self._provider_status[provider_type] = ProviderStatus(
                provider_type=provider_type,
                is_available=False,
                error=str(e),
                last_check=datetime.now(),
            )
        
        self.router.update_status(provider_type, self._provider_status[provider_type])
    
    async def generate(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
        task_type: TaskType = TaskType.TEXT_GENERATION,
        provider: Optional[ProviderType] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
        stream: bool = False,
        **kwargs,
    ) -> AIResponse:
        """
        Generate a response using the best available provider
        
        Args:
            prompt: Text prompt for generation
            messages: Chat messages (alternative to prompt)
            model: Specific model to use
            task_type: Type of task for routing
            provider: Force a specific provider
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Top-p sampling
            top_k: Top-k sampling
            stop_sequences: Stop sequences
            stream: Enable streaming (not yet implemented)
        
        Returns:
            AIResponse with generated content
        """
        if not self._initialized:
            await self.initialize()
        
        request = AIRequest(
            prompt=prompt,
            messages=messages,
            model=model,
            task_type=task_type,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop_sequences=stop_sequences,
            stream=stream,
            metadata=kwargs,
        )
        
        selected_provider = self.router.select_provider(
            task_type=task_type,
            provider_status=self._provider_status,
            force_provider=provider,
        )
        
        providers_tried = []
        last_error = None
        
        while True:
            providers_tried.append(selected_provider)
            
            try:
                response = await self._execute_request(selected_provider, request)
                
                self.router.update_metrics(
                    provider=selected_provider,
                    success=True,
                    latency_ms=response.latency_ms or 0,
                    tokens=response.usage.total_tokens if response.usage else 0,
                )
                
                self._record_request(request, response, selected_provider, success=True)
                
                return response
                
            except Exception as e:
                last_error = e
                
                self.router.update_metrics(
                    provider=selected_provider,
                    success=False,
                    latency_ms=0,
                )
                
                self._record_request(request, None, selected_provider, success=False, error=str(e))
                
                if self.enable_failover:
                    fallback = self._get_fallback_provider(selected_provider, providers_tried)
                    if fallback:
                        selected_provider = fallback
                        continue
                
                raise APIError(f"All providers failed: {last_error}")
    
    async def _execute_request(
        self,
        provider_type: ProviderType,
        request: AIRequest,
    ) -> AIResponse:
        """Execute request on a specific provider"""
        provider = self._providers.get(provider_type)
        if not provider:
            raise APIError(f"Provider {provider_type} not available")
        
        if not provider.is_initialized:
            await provider.initialize()
        
        return await provider.generate(request)
    
    def _get_fallback_provider(
        self,
        current: ProviderType,
        tried: List[ProviderType],
    ) -> Optional[ProviderType]:
        """Get a fallback provider that hasn't been tried"""
        all_providers = [ProviderType.GOOGLE, ProviderType.LOCAL]
        
        for provider in all_providers:
            if provider not in tried:
                status = self._provider_status.get(provider)
                if status is None or status.is_available:
                    return provider
        
        return None
    
    def _record_request(
        self,
        request: AIRequest,
        response: Optional[AIResponse],
        provider: ProviderType,
        success: bool,
        error: Optional[str] = None,
    ) -> None:
        """Record request for monitoring"""
        if not self.enable_monitoring:
            return
        
        record = {
            "request_id": request.request_id,
            "task_type": request.task_type.value,
            "provider": provider.value,
            "success": success,
            "timestamp": datetime.now().isoformat(),
            "latency_ms": response.latency_ms if response else None,
            "tokens": response.usage.total_tokens if response and response.usage else None,
            "error": error,
        }
        
        self._request_history.append(record)
        
        if len(self._request_history) > self._max_history_size:
            self._request_history = self._request_history[-self._max_history_size:]
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        provider: Optional[ProviderType] = None,
        **kwargs,
    ) -> AIResponse:
        """Convenience method for chat"""
        return await self.generate(
            messages=messages,
            model=model,
            task_type=TaskType.CHAT,
            provider=provider,
            **kwargs,
        )
    
    async def complete(
        self,
        prompt: str,
        model: Optional[str] = None,
        provider: Optional[ProviderType] = None,
        **kwargs,
    ) -> AIResponse:
        """Convenience method for completion"""
        return await self.generate(
            prompt=prompt,
            model=model,
            task_type=TaskType.COMPLETION,
            provider=provider,
            **kwargs,
        )
    
    async def generate_code(
        self,
        prompt: str,
        language: Optional[str] = None,
        model: Optional[str] = None,
        provider: Optional[ProviderType] = None,
        **kwargs,
    ) -> AIResponse:
        """Convenience method for code generation"""
        if language:
            prompt = f"Generate {language} code:\n{prompt}"
        
        return await self.generate(
            prompt=prompt,
            model=model,
            task_type=TaskType.CODE_GENERATION,
            provider=provider,
            **kwargs,
        )
    
    async def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status"""
        await self._update_all_status()
        
        return {
            "initialized": self._initialized,
            "providers": {
                provider_type.value: {
                    "available": status.is_available,
                    "latency_ms": status.latency_ms,
                    "last_check": status.last_check.isoformat(),
                    "error": status.error,
                }
                for provider_type, status in self._provider_status.items()
            },
            "metrics": {
                provider_type.value: {
                    "total_requests": metrics.total_requests,
                    "success_rate": metrics.success_rate,
                    "avg_latency_ms": metrics.avg_latency_ms,
                }
                for provider_type, metrics in self.router.get_metrics().items()
            },
            "routing_strategy": self.router.strategy.value,
        }
    
    async def list_models(self) -> Dict[str, List[str]]:
        """List available models from all providers"""
        if not self._initialized:
            await self.initialize()
        
        models = {}
        for provider_type, provider in self._providers.items():
            try:
                provider_models = await provider.list_models()
                models[provider_type.value] = provider_models
            except Exception:
                models[provider_type.value] = []
        
        return models
    
    async def close(self) -> None:
        """Cleanup all resources"""
        for provider in self._providers.values():
            await provider.close()
        self._providers.clear()
        self._initialized = False
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
