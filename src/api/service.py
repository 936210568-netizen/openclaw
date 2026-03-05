"""OpenClaw AI Service - High-level API"""

import asyncio
from typing import List, Dict, Optional, Any, Union

from src.core.base import AIResponse, TaskType, ProviderType
from src.core.config import get_config, Config
from src.utils.logging import get_logger, setup_logging
from src.utils.proxy import setup_proxy_from_config

from skills.ai_orchestrator import AIOrchestrator, RoutingStrategy


logger = get_logger(__name__)


class AIService:
    """
    High-level AI Service
    
    Provides a simple interface for AI operations with automatic
    provider management, failover, and monitoring.
    
    Example:
        async with AIService() as ai:
            response = await ai.chat("Hello, how are you?")
            print(response.content)
    """
    
    def __init__(
        self,
        config: Optional[Config] = None,
        strategy: RoutingStrategy = RoutingStrategy.AUTO,
        setup_logging: bool = True,
        setup_proxy: bool = True,
    ):
        self.config = config or get_config()
        self._orchestrator: Optional[AIOrchestrator] = None
        self._strategy = strategy
        
        if setup_logging:
            self._setup_logging()
        
        if setup_proxy:
            setup_proxy_from_config()
    
    def _setup_logging(self) -> None:
        """Setup logging"""
        setup_logging(
            level=self.config.logging.level,
            log_format=self.config.logging.format,
        )
    
    async def _get_orchestrator(self) -> AIOrchestrator:
        """Get or create orchestrator"""
        if self._orchestrator is None:
            self._orchestrator = AIOrchestrator(
                config=self.config,
                strategy=self._strategy,
            )
            await self._orchestrator.initialize()
        return self._orchestrator
    
    async def chat(
        self,
        message: Union[str, List[Dict[str, str]]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        provider: Optional[ProviderType] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AIResponse:
        """
        Chat with AI
        
        Args:
            message: User message or list of messages
            system_prompt: Optional system prompt
            model: Specific model to use
            provider: Force a specific provider (google, local)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        
        Returns:
            AIResponse with the generated content
        """
        orchestrator = await self._get_orchestrator()
        
        if isinstance(message, str):
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": message})
        else:
            messages = message
            if system_prompt:
                messages = [{"role": "system", "content": system_prompt}] + messages
        
        return await orchestrator.chat(
            messages=messages,
            model=model,
            provider=provider,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    
    async def complete(
        self,
        prompt: str,
        model: Optional[str] = None,
        provider: Optional[ProviderType] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
    ) -> AIResponse:
        """
        Complete a prompt
        
        Args:
            prompt: The prompt to complete
            model: Specific model to use
            provider: Force a specific provider
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stop_sequences: Stop sequences
        
        Returns:
            AIResponse with the completion
        """
        orchestrator = await self._get_orchestrator()
        
        return await orchestrator.complete(
            prompt=prompt,
            model=model,
            provider=provider,
            temperature=temperature,
            max_tokens=max_tokens,
            stop_sequences=stop_sequences,
        )
    
    async def generate_code(
        self,
        description: str,
        language: str = "python",
        model: Optional[str] = None,
        provider: Optional[ProviderType] = None,
    ) -> AIResponse:
        """
        Generate code from description
        
        Args:
            description: Description of what the code should do
            language: Programming language
            model: Specific model to use
            provider: Force a specific provider
        
        Returns:
            AIResponse with the generated code
        """
        orchestrator = await self._get_orchestrator()
        
        return await orchestrator.generate_code(
            prompt=description,
            language=language,
            model=model,
            provider=provider,
        )
    
    async def translate(
        self,
        text: str,
        target_language: str,
        source_language: Optional[str] = None,
        model: Optional[str] = None,
    ) -> AIResponse:
        """
        Translate text
        
        Args:
            text: Text to translate
            target_language: Target language
            source_language: Source language (auto-detect if not specified)
            model: Specific model to use
        
        Returns:
            AIResponse with the translation
        """
        orchestrator = await self._get_orchestrator()
        
        prompt = f"Translate the following text to {target_language}"
        if source_language:
            prompt += f" from {source_language}"
        prompt += f":\n\n{text}"
        
        return await orchestrator.generate(
            prompt=prompt,
            model=model,
            task_type=TaskType.TRANSLATION,
        )
    
    async def summarize(
        self,
        text: str,
        max_length: Optional[int] = None,
        model: Optional[str] = None,
    ) -> AIResponse:
        """
        Summarize text
        
        Args:
            text: Text to summarize
            max_length: Maximum summary length in words
            model: Specific model to use
        
        Returns:
            AIResponse with the summary
        """
        orchestrator = await self._get_orchestrator()
        
        prompt = "Summarize the following text"
        if max_length:
            prompt += f" in about {max_length} words"
        prompt += f":\n\n{text}"
        
        return await orchestrator.generate(
            prompt=prompt,
            model=model,
            task_type=TaskType.TEXT_GENERATION,
        )
    
    async def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        orchestrator = await self._get_orchestrator()
        return await orchestrator.get_status()
    
    async def list_models(self) -> Dict[str, List[str]]:
        """List available models"""
        orchestrator = await self._get_orchestrator()
        return await orchestrator.list_models()
    
    async def close(self) -> None:
        """Cleanup resources"""
        if self._orchestrator:
            await self._orchestrator.close()
            self._orchestrator = None
    
    async def __aenter__(self):
        await self._get_orchestrator()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


def create_ai_service(
    api_key: Optional[str] = None,
    strategy: str = "auto",
) -> AIService:
    """
    Create an AI service instance
    
    Args:
        api_key: Google API key (optional, uses env var if not provided)
        strategy: Routing strategy (auto, cost_optimized, quality_optimized, local_first, cloud_first)
    
    Returns:
        AIService instance
    """
    import os
    
    if api_key:
        os.environ["GOOGLE_API_KEY"] = api_key
    
    strategy_map = {
        "auto": RoutingStrategy.AUTO,
        "cost_optimized": RoutingStrategy.COST_OPTIMIZED,
        "quality_optimized": RoutingStrategy.QUALITY_OPTIMIZED,
        "speed_optimized": RoutingStrategy.SPEED_OPTIMIZED,
        "local_first": RoutingStrategy.LOCAL_FIRST,
        "cloud_first": RoutingStrategy.CLOUD_FIRST,
    }
    
    return AIService(strategy=strategy_map.get(strategy, RoutingStrategy.AUTO))
