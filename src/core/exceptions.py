"""OpenClaw Custom Exceptions"""

from typing import Optional, Any


class OpenClawError(Exception):
    """Base exception for OpenClaw"""
    
    def __init__(self, message: str, details: Optional[Any] = None):
        self.message = message
        self.details = details
        super().__init__(self.message)
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message} - Details: {self.details}"
        return self.message


class ConfigError(OpenClawError):
    """Configuration related errors"""
    pass


class APIError(OpenClawError):
    """API related errors"""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response: Optional[Any] = None,
        details: Optional[Any] = None
    ):
        self.status_code = status_code
        self.response = response
        super().__init__(message, details)
    
    def __str__(self) -> str:
        parts = [self.message]
        if self.status_code:
            parts.append(f"Status: {self.status_code}")
        if self.details:
            parts.append(f"Details: {self.details}")
        return " | ".join(parts)


class ConnectionError(OpenClawError):
    """Connection related errors"""
    
    def __init__(self, message: str, host: Optional[str] = None, port: Optional[int] = None):
        self.host = host
        self.port = port
        super().__init__(message)
    
    def __str__(self) -> str:
        if self.host:
            return f"{self.message} (host={self.host}, port={self.port})"
        return self.message


class ModelNotFoundError(OpenClawError):
    """Model not found error"""
    
    def __init__(self, model_name: str):
        self.model_name = model_name
        super().__init__(f"Model not found: {model_name}")


class RateLimitError(APIError):
    """Rate limit exceeded error"""
    
    def __init__(self, retry_after: Optional[int] = None):
        self.retry_after = retry_after
        message = "Rate limit exceeded"
        if retry_after:
            message += f", retry after {retry_after} seconds"
        super().__init__(message, status_code=429)


class AuthenticationError(APIError):
    """Authentication error"""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status_code=401)


class InferenceError(OpenClawError):
    """Inference related errors"""
    pass


class TimeoutError(OpenClawError):
    """Timeout error"""
    
    def __init__(self, timeout: float, operation: str = "request"):
        self.timeout = timeout
        self.operation = operation
        super().__init__(f"{operation} timed out after {timeout}s")
