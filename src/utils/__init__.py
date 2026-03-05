"""OpenClaw Utility Functions"""

from .logging import setup_logging, get_logger
from .proxy import setup_proxy, get_proxy_config

__all__ = ["setup_logging", "get_logger", "setup_proxy", "get_proxy_config"]
