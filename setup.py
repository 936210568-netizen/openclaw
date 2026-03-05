#!/usr/bin/env python3
"""OpenClaw AI Integration Setup"""

from setuptools import setup, find_packages
from pathlib import Path

this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="openclaw-ai",
    version="1.0.0",
    description="OpenClaw AI Integration - Google AI and Nano Banana Pro Support",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="OpenClaw Team",
    author_email="team@openclaw.dev",
    url="https://github.com/936210568-netizen/openclaw",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=[
        "google-generativeai>=0.8.0",
        "httpx>=0.27.0",
        "aiohttp>=3.9.0",
        "pyyaml>=6.0.1",
        "python-dotenv>=1.0.0",
        "pydantic>=2.6.0",
        "pydantic-settings>=2.2.0",
        "structlog>=24.1.0",
        "rich>=13.7.0",
        "anyio>=4.2.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "pytest-cov>=4.1.0",
        ],
        "local": [
            "torch>=2.2.0",
            "transformers>=4.38.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "openclaw-ai=core.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
