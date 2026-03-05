"""Tests for custom exceptions"""

import pytest

from src.core.exceptions import (
    OpenClawError,
    ConfigError,
    APIError,
    ConnectionError,
    ModelNotFoundError,
    RateLimitError,
    AuthenticationError,
    InferenceError,
    TimeoutError,
)


class TestOpenClawError:
    """Tests for OpenClawError"""
    
    def test_basic_error(self):
        error = OpenClawError("Something went wrong")
        
        assert str(error) == "Something went wrong"
        assert error.message == "Something went wrong"
        assert error.details is None
    
    def test_error_with_details(self):
        error = OpenClawError("Error", details={"code": 123})
        
        assert "Details: {'code': 123}" in str(error)
        assert error.details == {"code": 123}


class TestConfigError:
    """Tests for ConfigError"""
    
    def test_config_error(self):
        error = ConfigError("Invalid configuration")
        
        assert isinstance(error, OpenClawError)
        assert str(error) == "Invalid configuration"


class TestAPIError:
    """Tests for APIError"""
    
    def test_basic_api_error(self):
        error = APIError("API failed")
        
        assert str(error) == "API failed"
        assert error.status_code is None
    
    def test_api_error_with_status(self):
        error = APIError("Not found", status_code=404)
        
        assert "Status: 404" in str(error)
        assert error.status_code == 404
    
    def test_api_error_with_response(self):
        error = APIError("Error", response={"error": "bad request"})
        
        assert error.response == {"error": "bad request"}


class TestConnectionError:
    """Tests for ConnectionError"""
    
    def test_basic_connection_error(self):
        error = ConnectionError("Failed to connect")
        
        assert str(error) == "Failed to connect"
    
    def test_connection_error_with_host(self):
        error = ConnectionError("Failed", host="localhost", port=8080)
        
        assert "host=localhost" in str(error)
        assert "port=8080" in str(error)


class TestModelNotFoundError:
    """Tests for ModelNotFoundError"""
    
    def test_model_not_found(self):
        error = ModelNotFoundError("gpt-5")
        
        assert error.model_name == "gpt-5"
        assert "gpt-5" in str(error)


class TestRateLimitError:
    """Tests for RateLimitError"""
    
    def test_basic_rate_limit(self):
        error = RateLimitError()
        
        assert error.status_code == 429
        assert "Rate limit exceeded" in str(error)
    
    def test_rate_limit_with_retry(self):
        error = RateLimitError(retry_after=60)
        
        assert error.retry_after == 60
        assert "retry after 60 seconds" in str(error)


class TestAuthenticationError:
    """Tests for AuthenticationError"""
    
    def test_auth_error(self):
        error = AuthenticationError()
        
        assert error.status_code == 401
        assert "Authentication failed" in str(error)
    
    def test_custom_auth_error(self):
        error = AuthenticationError("Invalid API key")
        
        assert "Invalid API key" in str(error)


class TestInferenceError:
    """Tests for InferenceError"""
    
    def test_inference_error(self):
        error = InferenceError("Model inference failed")
        
        assert isinstance(error, OpenClawError)
        assert str(error) == "Model inference failed"


class TestTimeoutError:
    """Tests for TimeoutError"""
    
    def test_timeout_error(self):
        error = TimeoutError(30.0)
        
        assert error.timeout == 30.0
        assert "timed out after 30.0s" in str(error)
    
    def test_timeout_with_operation(self):
        error = TimeoutError(60.0, operation="inference")
        
        assert error.operation == "inference"
        assert "inference timed out" in str(error)
