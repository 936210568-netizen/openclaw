"""Nano Banana Pro Client - Local AI Inference Device"""

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, AsyncIterator

import httpx

from src.core.config import NanoBananaProConfig, get_config
from src.core.exceptions import (
    APIError,
    ConnectionError,
    ModelNotFoundError,
    InferenceError,
    TimeoutError,
)


@dataclass
class LocalInferenceResult:
    """Inference result from Nano Banana Pro"""
    text: str
    tokens_used: int
    model: str
    latency_ms: float
    finish_reason: str = "stop"


@dataclass
class ModelInfo:
    """Local model information"""
    name: str
    path: str
    model_type: str
    loaded: bool
    memory_usage_mb: float = 0.0
    parameters: int = 0


class NanoBananaProClient:
    """
    Nano Banana Pro Client
    
    Nano Banana Pro is a local AI inference device that supports
    running various models locally for fast, private inference.
    
    Supported endpoints:
    - /v1/inference - Run inference
    - /v1/models - List/manage models
    - /health - Health check
    - /status - Device status
    """
    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        config: Optional[NanoBananaProConfig] = None,
    ):
        self.config = config or get_config().nano_banana_pro
        self.host = host or self.config.host
        self.port = port or self.config.port
        self.base_url = f"http://{self.host}:{self.port}"
        
        self._client: Optional[httpx.AsyncClient] = None
        self._loaded_models: Dict[str, ModelInfo] = {}
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.config.timeout),
            )
        return self._client
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        retry_count: int = 0,
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic"""
        client = await self._get_client()
        
        try:
            if method == "GET":
                response = await client.get(endpoint)
            elif method == "POST":
                response = await client.post(endpoint, json=data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                raise ModelNotFoundError(data.get("model", "unknown") if data else "unknown")
            elif response.status_code == 503:
                if retry_count < self.config.max_retries:
                    await asyncio.sleep(0.5 * (retry_count + 1))
                    return await self._request(method, endpoint, data, retry_count + 1)
                raise APIError("Service unavailable", status_code=503)
            else:
                raise APIError(
                    f"Request failed: {response.text}",
                    status_code=response.status_code,
                )
                
        except httpx.ConnectError as e:
            raise ConnectionError(
                f"Failed to connect to Nano Banana Pro: {e}",
                host=self.host,
                port=self.port,
            )
        except httpx.TimeoutException:
            raise TimeoutError(self.config.timeout, "inference")
    
    async def health_check(self) -> bool:
        """Check if the device is healthy"""
        try:
            result = await self._request("GET", "/health")
            return result.get("status") == "healthy"
        except Exception:
            return False
    
    async def get_status(self) -> Dict[str, Any]:
        """Get device status"""
        try:
            return await self._request("GET", "/status")
        except ConnectionError:
            return {
                "status": "offline",
                "message": f"Cannot connect to {self.host}:{self.port}",
            }
    
    async def list_models(self) -> List[ModelInfo]:
        """List available models"""
        try:
            result = await self._request("GET", "/v1/models")
            models = []
            for model_data in result.get("models", []):
                models.append(ModelInfo(
                    name=model_data.get("name", ""),
                    path=model_data.get("path", ""),
                    model_type=model_data.get("type", "text-generation"),
                    loaded=model_data.get("loaded", False),
                    memory_usage_mb=model_data.get("memory_usage_mb", 0.0),
                    parameters=model_data.get("parameters", 0),
                ))
            return models
        except ConnectionError:
            return self._get_fallback_models()
    
    def _get_fallback_models(self) -> List[ModelInfo]:
        """Get fallback model list from config"""
        models = []
        for model_config in getattr(self.config, "available_models", []):
            if isinstance(model_config, dict):
                models.append(ModelInfo(
                    name=model_config.get("name", ""),
                    path=model_config.get("path", ""),
                    model_type=model_config.get("type", "text-generation"),
                    loaded=False,
                ))
        return models
    
    async def load_model(self, model_name: str) -> bool:
        """Load a model into memory"""
        try:
            result = await self._request(
                "POST",
                "/v1/models/load",
                {"model": model_name},
            )
            return result.get("status") == "loaded"
        except Exception as e:
            raise InferenceError(f"Failed to load model {model_name}: {e}")
    
    async def unload_model(self, model_name: str) -> bool:
        """Unload a model from memory"""
        try:
            result = await self._request(
                "POST",
                "/v1/models/unload",
                {"model": model_name},
            )
            return result.get("status") == "unloaded"
        except Exception as e:
            raise InferenceError(f"Failed to unload model {model_name}: {e}")
    
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
    ) -> LocalInferenceResult:
        """Generate text using local model"""
        model_name = model or self.config.default_model
        
        request_data = {
            "model": model_name,
            "prompt": prompt,
            "max_tokens": max_tokens or self.config.max_tokens,
            "temperature": temperature or self.config.temperature,
            "top_p": top_p or 0.9,
        }
        
        if stop_sequences:
            request_data["stop"] = stop_sequences
        
        start_time = time.time()
        
        try:
            result = await self._request("POST", "/v1/inference", request_data)
        except ConnectionError as e:
            raise InferenceError(f"Inference failed: {e}")
        
        latency_ms = (time.time() - start_time) * 1000
        
        return LocalInferenceResult(
            text=result.get("text", ""),
            tokens_used=result.get("tokens_used", 0),
            model=model_name,
            latency_ms=latency_ms,
            finish_reason=result.get("finish_reason", "stop"),
        )
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> LocalInferenceResult:
        """Chat with local model"""
        model_name = model or self.config.default_model
        
        prompt = self._format_chat_messages(messages)
        
        return await self.generate(
            prompt=prompt,
            model=model_name,
            max_tokens=max_tokens,
            temperature=temperature,
        )
    
    def _format_chat_messages(self, messages: List[Dict[str, str]]) -> str:
        """Format chat messages into a prompt"""
        formatted_parts = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                formatted_parts.append(f"System: {content}")
            elif role == "user":
                formatted_parts.append(f"User: {content}")
            elif role == "assistant":
                formatted_parts.append(f"Assistant: {content}")
        
        formatted_parts.append("Assistant:")
        return "\n\n".join(formatted_parts)
    
    async def generate_stream(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> AsyncIterator[str]:
        """Generate text with streaming"""
        model_name = model or self.config.default_model
        
        request_data = {
            "model": model_name,
            "prompt": prompt,
            "max_tokens": max_tokens or self.config.max_tokens,
            "temperature": temperature or self.config.temperature,
            "stream": True,
        }
        
        client = await self._get_client()
        
        try:
            async with client.stream(
                "POST",
                "/v1/inference",
                json=request_data,
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data != "[DONE]":
                            import json
                            chunk = json.loads(data)
                            if "text" in chunk:
                                yield chunk["text"]
        except Exception as e:
            raise InferenceError(f"Streaming failed: {e}")
    
    async def close(self) -> None:
        """Close the client"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None


class MockNanoBananaProClient(NanoBananaProClient):
    """
    Mock client for testing when actual device is not available
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._mock_mode = True
    
    async def health_check(self) -> bool:
        return True
    
    async def get_status(self) -> Dict[str, Any]:
        return {
            "status": "mock",
            "mode": "simulation",
            "loaded_models": ["llama-7b"],
        }
    
    async def list_models(self) -> List[ModelInfo]:
        return [
            ModelInfo(
                name="llama-7b",
                path="/models/llama-7b",
                model_type="text-generation",
                loaded=True,
                memory_usage_mb=8192.0,
                parameters=7000000000,
            ),
            ModelInfo(
                name="mistral-7b",
                path="/models/mistral-7b",
                model_type="text-generation",
                loaded=False,
            ),
        ]
    
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
    ) -> LocalInferenceResult:
        await asyncio.sleep(0.1)
        
        mock_response = f"[Mock Response for: {prompt[:50]}...]"
        
        return LocalInferenceResult(
            text=mock_response,
            tokens_used=len(mock_response.split()),
            model=model or "llama-7b",
            latency_ms=100.0,
            finish_reason="stop",
        )
