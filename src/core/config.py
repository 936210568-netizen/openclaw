"""OpenClaw Configuration Management"""

import os
import re
from pathlib import Path
from typing import Any, Dict, Optional, Union
from functools import lru_cache

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

from .exceptions import ConfigError


class GoogleAIConfig(BaseModel):
    """Google AI Configuration"""
    api_key: str = Field(default="", description="Google AI API Key")
    default_model: str = Field(default="gemini-2.0-flash", description="Default model")
    temperature: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=0.95, ge=0, le=1)
    top_k: int = Field(default=40, ge=1)
    max_output_tokens: int = Field(default=8192, ge=1)
    timeout: int = Field(default=60, ge=1)
    max_retries: int = Field(default=3, ge=0)


class NanoBananaProConfig(BaseModel):
    """Nano Banana Pro Configuration"""
    host: str = Field(default="localhost", description="Device host")
    port: int = Field(default=8080, description="Device port")
    default_model: str = Field(default="llama-7b", description="Default local model")
    max_tokens: int = Field(default=2048, ge=1)
    temperature: float = Field(default=0.7, ge=0, le=2)
    timeout: int = Field(default=30, ge=1)
    max_retries: int = Field(default=3, ge=0)


class OrchestratorConfig(BaseModel):
    """AI Orchestrator Configuration"""
    default_provider: str = Field(default="auto", description="Default AI provider")
    failover_enabled: bool = Field(default=True, description="Enable failover")
    load_balancing: bool = Field(default=True, description="Enable load balancing")


class ProxyConfig(BaseModel):
    """Proxy Configuration"""
    enabled: bool = Field(default=False, description="Enable proxy")
    http_proxy: str = Field(default="", description="HTTP proxy URL")
    https_proxy: str = Field(default="", description="HTTPS proxy URL")
    socks5_proxy: str = Field(default="", description="SOCKS5 proxy URL")


class LoggingConfig(BaseModel):
    """Logging Configuration"""
    level: str = Field(default="INFO", description="Log level")
    format: str = Field(default="json", description="Log format")


class Config(BaseSettings):
    """Main Configuration Class"""
    
    google_ai: GoogleAIConfig = Field(default_factory=GoogleAIConfig)
    nano_banana_pro: NanoBananaProConfig = Field(default_factory=NanoBananaProConfig)
    orchestrator: OrchestratorConfig = Field(default_factory=OrchestratorConfig)
    proxy: ProxyConfig = Field(default_factory=ProxyConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    
    class Config:
        env_prefix = "OPENCLAW_"
        env_nested_delimiter = "__"

    @classmethod
    def from_yaml(cls, config_dir: Union[str, Path]) -> "Config":
        """Load configuration from YAML files"""
        config_dir = Path(config_dir)
        config_data: Dict[str, Any] = {}
        
        config_files = [
            "api_config.yaml",
            "model_config.yaml",
            "proxy_config.yaml",
        ]
        
        for config_file in config_files:
            file_path = config_dir / config_file
            if file_path.exists():
                with open(file_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                    if data:
                        data = cls._resolve_env_vars(data)
                        config_data.update(data)
        
        return cls._parse_config(config_data)
    
    @classmethod
    def _resolve_env_vars(cls, data: Any) -> Any:
        """Resolve environment variables in config values"""
        if isinstance(data, dict):
            return {k: cls._resolve_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [cls._resolve_env_vars(item) for item in data]
        elif isinstance(data, str):
            pattern = r'\$\{(\w+)\}'
            matches = re.findall(pattern, data)
            for var_name in matches:
                env_value = os.environ.get(var_name, "")
                data = data.replace(f"${{{var_name}}}", env_value)
            return data
        return data
    
    @classmethod
    def _parse_config(cls, data: Dict[str, Any]) -> "Config":
        """Parse configuration data into Config object"""
        google_ai_data = data.get("google_ai", {})
        google_ai = GoogleAIConfig(
            api_key=google_ai_data.get("api_key", os.environ.get("GOOGLE_API_KEY", "")),
            default_model=google_ai_data.get("default_model", "gemini-2.0-flash"),
            temperature=google_ai_data.get("generation_config", {}).get("temperature", 0.7),
            top_p=google_ai_data.get("generation_config", {}).get("top_p", 0.95),
            top_k=google_ai_data.get("generation_config", {}).get("top_k", 40),
            max_output_tokens=google_ai_data.get("generation_config", {}).get("max_output_tokens", 8192),
            timeout=google_ai_data.get("request", {}).get("timeout", 60),
            max_retries=google_ai_data.get("request", {}).get("max_retries", 3),
        )
        
        nano_data = data.get("nano_banana_pro", {})
        nano_banana_pro = NanoBananaProConfig(
            host=nano_data.get("host", "localhost"),
            port=nano_data.get("port", 8080),
            default_model=nano_data.get("default_model", "llama-7b"),
            max_tokens=nano_data.get("inference_config", {}).get("max_tokens", 2048),
            temperature=nano_data.get("inference_config", {}).get("temperature", 0.7),
            timeout=nano_data.get("connection", {}).get("timeout", 30),
            max_retries=nano_data.get("connection", {}).get("max_retries", 3),
        )
        
        orch_data = data.get("orchestrator", {})
        orchestrator = OrchestratorConfig(
            default_provider=orch_data.get("default_provider", "auto"),
            failover_enabled=orch_data.get("failover", {}).get("enabled", True),
            load_balancing=orch_data.get("load_balancing", {}).get("enabled", True),
        )
        
        proxy_data = data.get("proxy", {})
        proxy = ProxyConfig(
            enabled=proxy_data.get("enabled", False),
            http_proxy=proxy_data.get("http_proxy", ""),
            https_proxy=proxy_data.get("https_proxy", ""),
            socks5_proxy=proxy_data.get("socks5_proxy", ""),
        )
        
        logging_data = data.get("logging", {})
        logging_config = LoggingConfig(
            level=logging_data.get("level", "INFO"),
            format=logging_data.get("format", "json"),
        )
        
        return cls(
            google_ai=google_ai,
            nano_banana_pro=nano_banana_pro,
            orchestrator=orchestrator,
            proxy=proxy,
            logging=logging_config,
        )


_config: Optional[Config] = None


def get_config(config_dir: Optional[Union[str, Path]] = None, reload: bool = False) -> Config:
    """Get the global configuration instance"""
    global _config
    
    if _config is None or reload:
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent / "config"
        _config = Config.from_yaml(config_dir)
    
    return _config


def load_config(config_dir: Union[str, Path]) -> Config:
    """Load configuration from a specific directory"""
    return Config.from_yaml(config_dir)
