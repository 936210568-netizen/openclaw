"""OpenClaw Proxy Utilities"""

import os
from typing import Optional, Dict

from src.core.config import ProxyConfig, get_config


def setup_proxy(
    http_proxy: Optional[str] = None,
    https_proxy: Optional[str] = None,
    socks5_proxy: Optional[str] = None,
    no_proxy: Optional[str] = None,
) -> None:
    """
    Setup proxy environment variables
    
    Args:
        http_proxy: HTTP proxy URL
        https_proxy: HTTPS proxy URL
        socks5_proxy: SOCKS5 proxy URL
        no_proxy: Comma-separated list of hosts to bypass proxy
    """
    if http_proxy:
        os.environ["HTTP_PROXY"] = http_proxy
        os.environ["http_proxy"] = http_proxy
    
    if https_proxy:
        os.environ["HTTPS_PROXY"] = https_proxy
        os.environ["https_proxy"] = https_proxy
    
    if socks5_proxy:
        os.environ["ALL_PROXY"] = socks5_proxy
        os.environ["all_proxy"] = socks5_proxy
    
    if no_proxy:
        os.environ["NO_PROXY"] = no_proxy
        os.environ["no_proxy"] = no_proxy


def setup_proxy_from_config() -> None:
    """Setup proxy from configuration"""
    config = get_config()
    proxy_config = config.proxy
    
    if not proxy_config.enabled:
        return
    
    setup_proxy(
        http_proxy=proxy_config.http_proxy,
        https_proxy=proxy_config.https_proxy,
        socks5_proxy=proxy_config.socks5_proxy,
    )


def get_proxy_config() -> Dict[str, str]:
    """Get proxy configuration for httpx/aiohttp"""
    config = get_config()
    proxy_config = config.proxy
    
    if not proxy_config.enabled:
        return {}
    
    proxies = {}
    
    if proxy_config.http_proxy:
        proxies["http://"] = proxy_config.http_proxy
    
    if proxy_config.https_proxy:
        proxies["https://"] = proxy_config.https_proxy
    
    return proxies


def setup_proxy_preset(preset: str) -> None:
    """
    Setup proxy from a preset
    
    Presets:
    - clash: HTTP 7890, SOCKS5 7891
    - v2ray: HTTP 10809, SOCKS5 10808
    - shadowsocks: SOCKS5 1080
    """
    presets = {
        "clash": {
            "http_proxy": "http://127.0.0.1:7890",
            "https_proxy": "http://127.0.0.1:7890",
            "socks5_proxy": "socks5://127.0.0.1:7891",
        },
        "v2ray": {
            "http_proxy": "http://127.0.0.1:10809",
            "https_proxy": "http://127.0.0.1:10809",
            "socks5_proxy": "socks5://127.0.0.1:10808",
        },
        "shadowsocks": {
            "socks5_proxy": "socks5://127.0.0.1:1080",
        },
    }
    
    if preset not in presets:
        raise ValueError(f"Unknown preset: {preset}. Available: {list(presets.keys())}")
    
    setup_proxy(**presets[preset])


def clear_proxy() -> None:
    """Clear all proxy settings"""
    proxy_vars = [
        "HTTP_PROXY", "http_proxy",
        "HTTPS_PROXY", "https_proxy",
        "ALL_PROXY", "all_proxy",
        "NO_PROXY", "no_proxy",
    ]
    
    for var in proxy_vars:
        os.environ.pop(var, None)
