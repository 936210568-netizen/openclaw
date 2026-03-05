"""Tests for configuration module"""

import os
import pytest
import tempfile
from pathlib import Path

from src.core.config import (
    Config,
    GoogleAIConfig,
    NanoBananaProConfig,
    get_config,
    load_config,
)


class TestGoogleAIConfig:
    """Tests for GoogleAIConfig"""
    
    def test_default_values(self):
        config = GoogleAIConfig()
        
        assert config.default_model == "gemini-2.0-flash"
        assert config.temperature == 0.7
        assert config.top_p == 0.95
        assert config.top_k == 40
        assert config.max_output_tokens == 8192
        assert config.timeout == 60
        assert config.max_retries == 3
    
    def test_custom_values(self):
        config = GoogleAIConfig(
            api_key="test-key",
            default_model="gemini-pro",
            temperature=0.5,
        )
        
        assert config.api_key == "test-key"
        assert config.default_model == "gemini-pro"
        assert config.temperature == 0.5


class TestNanoBananaProConfig:
    """Tests for NanoBananaProConfig"""
    
    def test_default_values(self):
        config = NanoBananaProConfig()
        
        assert config.host == "localhost"
        assert config.port == 8080
        assert config.default_model == "llama-7b"
        assert config.max_tokens == 2048
        assert config.temperature == 0.7
        assert config.timeout == 30
    
    def test_custom_values(self):
        config = NanoBananaProConfig(
            host="192.168.1.100",
            port=9090,
            default_model="mistral-7b",
        )
        
        assert config.host == "192.168.1.100"
        assert config.port == 9090
        assert config.default_model == "mistral-7b"


class TestConfig:
    """Tests for main Config class"""
    
    def test_default_config(self):
        config = Config()
        
        assert isinstance(config.google_ai, GoogleAIConfig)
        assert isinstance(config.nano_banana_pro, NanoBananaProConfig)
    
    def test_from_yaml(self):
        yaml_content = """
google_ai:
  default_model: "gemini-1.5-flash"
  generation_config:
    temperature: 0.8
    max_output_tokens: 4096

nano_banana_pro:
  host: "192.168.1.50"
  port: 8888
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            config_file = Path(tmpdir) / "api_config.yaml"
            config_file.write_text(yaml_content)
            
            config = Config.from_yaml(tmpdir)
            
            assert config.google_ai.default_model == "gemini-1.5-flash"
            assert config.google_ai.temperature == 0.8
            assert config.google_ai.max_output_tokens == 4096
            assert config.nano_banana_pro.host == "192.168.1.50"
            assert config.nano_banana_pro.port == 8888
    
    def test_env_var_resolution(self):
        os.environ["TEST_API_KEY"] = "my-test-key"
        
        yaml_content = """
google_ai:
  api_key: ${TEST_API_KEY}
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            config_file = Path(tmpdir) / "api_config.yaml"
            config_file.write_text(yaml_content)
            
            config = Config.from_yaml(tmpdir)
            
            assert config.google_ai.api_key == "my-test-key"
        
        del os.environ["TEST_API_KEY"]


class TestGetConfig:
    """Tests for get_config function"""
    
    def test_get_config_singleton(self):
        config1 = get_config(reload=True)
        config2 = get_config()
        
        assert config1 is config2
    
    def test_get_config_reload(self):
        config1 = get_config(reload=True)
        config2 = get_config(reload=True)
        
        assert config1 is not config2
