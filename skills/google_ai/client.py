"""Google Generative AI Client"""

import os
import asyncio
from typing import Any, Dict, List, Optional, AsyncIterator
from dataclasses import dataclass
import time

try:
    import google.generativeai as genai
    from google.generativeai.types import GenerationConfig, HarmCategory, HarmBlockThreshold
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    genai = None
    GenerationConfig = None
    HarmCategory = None
    HarmBlockThreshold = None

from src.core.config import GoogleAIConfig, get_config
from src.core.exceptions import (
    APIError,
    AuthenticationError,
    RateLimitError,
    ConfigError,
)


@dataclass
class GenerationResult:
    """Generation result from Google AI"""
    text: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    finish_reason: str
    model: str
    latency_ms: float


class GoogleAIClient:
    """Google Generative AI Client"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        config: Optional[GoogleAIConfig] = None,
    ):
        if not GENAI_AVAILABLE:
            raise ImportError(
                "google-generativeai package is required. "
                "Install it with: pip install google-generativeai"
            )
        
        self.config = config or get_config().google_ai
        self.api_key = api_key or self.config.api_key or os.environ.get("GOOGLE_API_KEY")
        
        if not self.api_key:
            raise ConfigError(
                "Google API key is required. "
                "Set GOOGLE_API_KEY environment variable or pass api_key parameter."
            )
        
        genai.configure(api_key=self.api_key)
        self._model_cache: Dict[str, Any] = {}
    
    def _get_model(self, model_name: Optional[str] = None) -> Any:
        """Get or create a model instance"""
        model_name = model_name or self.config.default_model
        
        if model_name not in self._model_cache:
            self._model_cache[model_name] = genai.GenerativeModel(model_name)
        
        return self._model_cache[model_name]
    
    def _get_generation_config(
        self,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        max_output_tokens: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
    ) -> Any:
        """Create generation config"""
        return GenerationConfig(
            temperature=temperature or self.config.temperature,
            top_p=top_p or self.config.top_p,
            top_k=top_k or self.config.top_k,
            max_output_tokens=max_output_tokens or self.config.max_output_tokens,
            stop_sequences=stop_sequences,
        )
    
    def _get_safety_settings(self) -> List[Dict[str, Any]]:
        """Get safety settings"""
        return [
            {
                "category": HarmCategory.HARM_CATEGORY_HARASSMENT,
                "threshold": HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            },
            {
                "category": HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                "threshold": HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            },
            {
                "category": HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                "threshold": HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            },
            {
                "category": HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                "threshold": HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            },
        ]
    
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        max_output_tokens: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
        system_instruction: Optional[str] = None,
    ) -> GenerationResult:
        """Generate text from a prompt"""
        model_name = model or self.config.default_model
        
        if system_instruction:
            model_instance = genai.GenerativeModel(
                model_name,
                system_instruction=system_instruction,
            )
        else:
            model_instance = self._get_model(model_name)
        
        generation_config = self._get_generation_config(
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            max_output_tokens=max_output_tokens,
            stop_sequences=stop_sequences,
        )
        
        start_time = time.time()
        
        try:
            response = await asyncio.to_thread(
                model_instance.generate_content,
                prompt,
                generation_config=generation_config,
                safety_settings=self._get_safety_settings(),
            )
        except Exception as e:
            error_msg = str(e)
            if "API_KEY" in error_msg.upper() or "PERMISSION" in error_msg.upper():
                raise AuthenticationError(f"Authentication failed: {error_msg}")
            elif "RATE_LIMIT" in error_msg.upper() or "QUOTA" in error_msg.upper():
                raise RateLimitError()
            else:
                raise APIError(f"Google AI API error: {error_msg}")
        
        latency_ms = (time.time() - start_time) * 1000
        
        usage = getattr(response, "usage_metadata", None)
        prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
        completion_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
        
        finish_reason = "stop"
        if response.candidates:
            candidate = response.candidates[0]
            finish_reason = str(getattr(candidate, "finish_reason", "stop"))
        
        return GenerationResult(
            text=response.text,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            finish_reason=finish_reason,
            model=model_name,
            latency_ms=latency_ms,
        )
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        max_output_tokens: Optional[int] = None,
        system_instruction: Optional[str] = None,
    ) -> GenerationResult:
        """Chat with the model"""
        model_name = model or self.config.default_model
        
        if system_instruction:
            model_instance = genai.GenerativeModel(
                model_name,
                system_instruction=system_instruction,
            )
        else:
            model_instance = self._get_model(model_name)
        
        generation_config = self._get_generation_config(
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            max_output_tokens=max_output_tokens,
        )
        
        chat_history = []
        for msg in messages[:-1]:
            role = "user" if msg["role"] == "user" else "model"
            chat_history.append({"role": role, "parts": [msg["content"]]})
        
        chat = model_instance.start_chat(history=chat_history)
        
        start_time = time.time()
        
        try:
            last_message = messages[-1]["content"]
            response = await asyncio.to_thread(
                chat.send_message,
                last_message,
                generation_config=generation_config,
                safety_settings=self._get_safety_settings(),
            )
        except Exception as e:
            error_msg = str(e)
            if "API_KEY" in error_msg.upper() or "PERMISSION" in error_msg.upper():
                raise AuthenticationError(f"Authentication failed: {error_msg}")
            elif "RATE_LIMIT" in error_msg.upper() or "QUOTA" in error_msg.upper():
                raise RateLimitError()
            else:
                raise APIError(f"Google AI API error: {error_msg}")
        
        latency_ms = (time.time() - start_time) * 1000
        
        usage = getattr(response, "usage_metadata", None)
        prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
        completion_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
        
        return GenerationResult(
            text=response.text,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            finish_reason="stop",
            model=model_name,
            latency_ms=latency_ms,
        )
    
    async def generate_stream(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        max_output_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Generate text with streaming"""
        model_name = model or self.config.default_model
        model_instance = self._get_model(model_name)
        
        generation_config = self._get_generation_config(
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            max_output_tokens=max_output_tokens,
        )
        
        try:
            response = await asyncio.to_thread(
                model_instance.generate_content,
                prompt,
                generation_config=generation_config,
                safety_settings=self._get_safety_settings(),
                stream=True,
            )
            
            for chunk in response:
                if chunk.text:
                    yield chunk.text
                    
        except Exception as e:
            error_msg = str(e)
            raise APIError(f"Google AI streaming error: {error_msg}")
    
    async def list_models(self) -> List[str]:
        """List available models"""
        try:
            models = await asyncio.to_thread(genai.list_models)
            return [
                model.name.replace("models/", "")
                for model in models
                if "generateContent" in model.supported_generation_methods
            ]
        except Exception as e:
            raise APIError(f"Failed to list models: {e}")
    
    async def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        """Count tokens in text"""
        model_instance = self._get_model(model)
        try:
            result = await asyncio.to_thread(
                model_instance.count_tokens,
                text,
            )
            return result.total_tokens
        except Exception as e:
            raise APIError(f"Failed to count tokens: {e}")
