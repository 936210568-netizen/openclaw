# OpenClaw AI 部署指南

本文档介绍如何部署和配置 OpenClaw AI 系统。

## 目录

- [系统要求](#系统要求)
- [安装步骤](#安装步骤)
- [配置说明](#配置说明)
- [环境变量](#环境变量)
- [代理配置](#代理配置)
- [Nano Banana Pro 设置](#nano-banana-pro-设置)
- [生产环境部署](#生产环境部署)
- [故障排除](#故障排除)

---

## 系统要求

### 最低要求

- **Python**: 3.8 或更高版本
- **内存**: 4GB RAM
- **存储**: 500MB 可用空间

### 推荐配置

- **Python**: 3.10+
- **内存**: 8GB+ RAM
- **存储**: 2GB+ 可用空间
- **GPU**: NVIDIA GPU（用于本地推理）

### 依赖服务

- **Google AI API**: 需要有效的 API 密钥
- **Nano Banana Pro**: 可选，用于本地推理

---

## 安装步骤

### 1. 克隆项目

```bash
git clone https://github.com/936210568-netizen/openclaw.git
cd openclaw
```

### 2. 创建虚拟环境

```bash
# 使用 venv
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
.\venv\Scripts\activate  # Windows

# 或使用 conda
conda create -n openclaw python=3.10
conda activate openclaw
```

### 3. 安装依赖

```bash
# 基础安装
pip install -r requirements.txt

# 开发模式安装
pip install -e ".[dev]"

# 包含本地推理支持
pip install -e ".[local]"
```

### 4. 配置 API 密钥

```bash
# 设置 Google API 密钥
export GOOGLE_API_KEY="your-api-key-here"

# 或创建 .env 文件
echo 'GOOGLE_API_KEY=your-api-key-here' > .env
```

### 5. 验证安装

```bash
# 运行测试
pytest tests/ -v

# 运行示例
python examples/basic_usage.py
```

---

## 配置说明

### 配置文件结构

```
config/
├── api_config.yaml      # API 配置
├── model_config.yaml    # 模型配置
└── proxy_config.yaml    # 代理配置
```

### api_config.yaml

```yaml
# Google AI 配置
google_ai:
  api_key: ${GOOGLE_API_KEY}  # 使用环境变量
  default_model: "gemini-2.0-flash"
  generation_config:
    temperature: 0.7
    top_p: 0.95
    top_k: 40
    max_output_tokens: 8192
  request:
    timeout: 60
    max_retries: 3

# Nano Banana Pro 配置
nano_banana_pro:
  host: "localhost"
  port: 8080
  default_model: "llama-7b"
  inference_config:
    max_tokens: 2048
    temperature: 0.7

# 编排器配置
orchestrator:
  default_provider: "auto"
  failover:
    enabled: true
    max_attempts: 3
```

### model_config.yaml

```yaml
models:
  google:
    gemini-2.0-flash:
      display_name: "Gemini 2.0 Flash"
      capabilities:
        - text_generation
        - code_generation
        - multimodal

  local:
    llama-7b:
      display_name: "LLaMA 7B"
      capabilities:
        - text_generation
        - code_generation
```

---

## 环境变量

| 变量名 | 描述 | 必需 | 默认值 |
|--------|------|------|--------|
| `GOOGLE_API_KEY` | Google AI API 密钥 | 是 | - |
| `NANO_BANANA_HOST` | Nano Banana Pro 地址 | 否 | localhost |
| `NANO_BANANA_PORT` | Nano Banana Pro 端口 | 否 | 8080 |
| `OPENCLAW_LOG_LEVEL` | 日志级别 | 否 | INFO |
| `OPENCLAW_LOG_FORMAT` | 日志格式 (console/json) | 否 | console |
| `HTTP_PROXY` | HTTP 代理 | 否 | - |
| `HTTPS_PROXY` | HTTPS 代理 | 否 | - |

### 使用 .env 文件

```bash
# .env 文件示例
GOOGLE_API_KEY=your-api-key
NANO_BANANA_HOST=192.168.1.100
NANO_BANANA_PORT=8080
OPENCLAW_LOG_LEVEL=DEBUG
```

---

## 代理配置

### 中国大陆用户

由于网络限制，中国大陆用户可能需要配置代理才能访问 Google AI API。

#### 方法 1: 环境变量

```bash
export HTTP_PROXY="http://127.0.0.1:7890"
export HTTPS_PROXY="http://127.0.0.1:7890"
```

#### 方法 2: 配置文件

编辑 `config/proxy_config.yaml`:

```yaml
proxy:
  enabled: true
  http_proxy: "http://127.0.0.1:7890"
  https_proxy: "http://127.0.0.1:7890"
```

#### 方法 3: 代码中设置

```python
from src.utils.proxy import setup_proxy_preset

# 使用预设
setup_proxy_preset("clash")  # Clash 代理
setup_proxy_preset("v2ray")  # V2Ray 代理

# 或自定义
from src.utils.proxy import setup_proxy
setup_proxy(
    http_proxy="http://127.0.0.1:7890",
    https_proxy="http://127.0.0.1:7890",
)
```

### 常用代理预设

| 预设 | HTTP 端口 | SOCKS5 端口 |
|------|----------|-------------|
| clash | 7890 | 7891 |
| v2ray | 10809 | 10808 |
| shadowsocks | - | 1080 |

---

## Nano Banana Pro 设置

### 设备连接

1. 确保 Nano Banana Pro 设备已启动
2. 确认设备 IP 地址和端口
3. 配置连接参数

```yaml
# config/api_config.yaml
nano_banana_pro:
  host: "192.168.1.100"  # 设备 IP
  port: 8080
```

### 模型管理

```python
from skills.local_ai import NanoBananaProClient

client = NanoBananaProClient(host="192.168.1.100", port=8080)

# 列出可用模型
models = await client.list_models()

# 加载模型
await client.load_model("llama-7b")

# 卸载模型
await client.unload_model("llama-7b")
```

### 健康检查

```python
is_healthy = await client.health_check()
status = await client.get_status()
```

---

## 生产环境部署

### Docker 部署

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app
ENV OPENCLAW_LOG_FORMAT=json

CMD ["python", "-m", "your_app"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  openclaw:
    build: .
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - OPENCLAW_LOG_LEVEL=INFO
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
    restart: unless-stopped
```

### Kubernetes 部署

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: openclaw-ai
spec:
  replicas: 3
  selector:
    matchLabels:
      app: openclaw-ai
  template:
    metadata:
      labels:
        app: openclaw-ai
    spec:
      containers:
      - name: openclaw
        image: openclaw-ai:latest
        env:
        - name: GOOGLE_API_KEY
          valueFrom:
            secretKeyRef:
              name: openclaw-secrets
              key: google-api-key
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
```

### 日志配置

生产环境建议使用 JSON 格式日志：

```yaml
# config/api_config.yaml
logging:
  level: "INFO"
  format: "json"
  output:
    - type: "console"
    - type: "file"
      path: "/var/log/openclaw/app.log"
      rotation: "daily"
      retention: 30
```

---

## 故障排除

### 常见问题

#### 1. API 密钥错误

**错误**: `AuthenticationError: Authentication failed`

**解决方案**:
- 检查 `GOOGLE_API_KEY` 环境变量是否正确设置
- 确认 API 密钥有效且未过期
- 检查 API 密钥是否有足够的权限

```bash
# 验证环境变量
echo $GOOGLE_API_KEY
```

#### 2. 网络连接问题

**错误**: `ConnectionError: Failed to connect`

**解决方案**:
- 检查网络连接
- 配置代理（中国大陆用户）
- 检查防火墙设置

```python
# 测试连接
import httpx
async with httpx.AsyncClient() as client:
    response = await client.get("https://generativelanguage.googleapis.com")
    print(response.status_code)
```

#### 3. 速率限制

**错误**: `RateLimitError: Rate limit exceeded`

**解决方案**:
- 减少请求频率
- 实现请求队列
- 升级 API 配额

```python
# 使用重试
import asyncio

async def with_retry(func, max_retries=3):
    for i in range(max_retries):
        try:
            return await func()
        except RateLimitError as e:
            if i < max_retries - 1:
                await asyncio.sleep(e.retry_after or 60)
            else:
                raise
```

#### 4. 本地设备连接失败

**错误**: `ConnectionError: Cannot connect to Nano Banana Pro`

**解决方案**:
- 确认设备已启动
- 检查 IP 地址和端口
- 验证网络连通性

```bash
# 测试连接
curl http://192.168.1.100:8080/health
```

#### 5. 模块导入错误

**错误**: `ModuleNotFoundError`

**解决方案**:
- 确保在项目根目录运行
- 检查 PYTHONPATH 设置
- 重新安装依赖

```bash
# 添加项目到 PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# 或使用开发模式安装
pip install -e .
```

### 调试模式

启用详细日志：

```python
from src.utils.logging import setup_logging

setup_logging(level="DEBUG", log_format="console")
```

或设置环境变量：

```bash
export OPENCLAW_LOG_LEVEL=DEBUG
```

### 获取帮助

- 查看文档: `docs/` 目录
- 提交 Issue: GitHub Issues
- 社区讨论: GitHub Discussions
