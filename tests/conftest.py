"""Pytest configuration and fixtures"""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("GOOGLE_API_KEY", "test-api-key")


@pytest.fixture
def mock_api_key():
    """Fixture for mock API key"""
    original = os.environ.get("GOOGLE_API_KEY")
    os.environ["GOOGLE_API_KEY"] = "test-api-key-12345"
    yield "test-api-key-12345"
    if original:
        os.environ["GOOGLE_API_KEY"] = original
    else:
        os.environ.pop("GOOGLE_API_KEY", None)


@pytest.fixture
def temp_config_dir(tmp_path):
    """Fixture for temporary config directory"""
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    
    api_config = config_dir / "api_config.yaml"
    api_config.write_text("""
google_ai:
  default_model: "gemini-2.0-flash"
  generation_config:
    temperature: 0.7

nano_banana_pro:
  host: "localhost"
  port: 8080
""")
    
    return config_dir


@pytest.fixture
def sample_messages():
    """Fixture for sample chat messages"""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"},
        {"role": "assistant", "content": "Hi! How can I help you?"},
        {"role": "user", "content": "What is Python?"},
    ]
