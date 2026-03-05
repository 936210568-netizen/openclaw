# OpenClaw AI 故障排除指南

本文档帮助您诊断和解决使用 OpenClaw AI 时可能遇到的问题。

## 目录

- [快速诊断](#快速诊断)
- [认证问题](#认证问题)
- [网络问题](#网络问题)
- [性能问题](#性能问题)
- [本地推理问题](#本地推理问题)
- [配置问题](#配置问题)
- [日志分析](#日志分析)

---

## 快速诊断

运行诊断脚本检查系统状态：

```python
#!/usr/bin/env python3
"""诊断脚本"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

async def diagnose():
    print("=" * 50)
    print("OpenClaw AI 系统诊断")
    print("=" * 50)
    
    # 1. 检查 Python 版本
    print(f"\n1. Python 版本: {sys.version}")
    
    # 2. 检查环境变量
    print("\n2. 环境变量:")
    api_key = os.environ.get("GOOGLE_API_KEY")
    print(f"   GOOGLE_API_KEY: {'已设置' if api_key else '未设置'}")
    
    # 3. 检查依赖
    print("\n3. 依赖检查:")
    try:
        import google.generativeai
        print("   google-generativeai: ✓")
    except ImportError:
        print("   google-generativeai: ✗ (未安装)")
    
    try:
        import httpx
        print("   httpx: ✓")
    except ImportError:
        print("   httpx: ✗ (未安装)")
    
    # 4. 检查配置文件
    print("\n4. 配置文件:")
    from pathlib import Path
    config_dir = Path(__file__).parent.parent / "config"
    for config_file in ["api_config.yaml", "model_config.yaml", "proxy_config.yaml"]:
        path = config_dir / config_file
        status = "✓" if path.exists() else "✗"
        print(f"   {config_file}: {status}")
    
    # 5. 测试网络连接
    print("\n5. 网络连接:")
    try:
        import httpx
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get("https://www.google.com")
            print(f"   Google: ✓ (状态码 {response.status_code})")
    except Exception as e:
        print(f"   Google: ✗ ({e})")
    
    # 6. 测试 API 连接
    print("\n6. Google AI API:")
    if api_key:
        try:
            from skills.google_ai import GoogleAIClient
            client = GoogleAIClient()
            models = await client.list_models()
            print(f"   API 连接: ✓ (找到 {len(models)} 个模型)")
        except Exception as e:
            print(f"   API 连接: ✗ ({e})")
    else:
        print("   API 连接: 跳过 (未设置 API 密钥)")
    
    # 7. 测试本地设备
    print("\n7. Nano Banana Pro:")
    try:
        from skills.local_ai import NanoBananaProClient
        client = NanoBananaProClient()
        is_healthy = await client.health_check()
        if is_healthy:
            print("   设备连接: ✓")
        else:
            print("   设备连接: ✗ (设备不可用)")
        await client.close()
    except Exception as e:
        print(f"   设备连接: ✗ ({e})")
    
    print("\n" + "=" * 50)
    print("诊断完成")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(diagnose())
```

---

## 认证问题

### 错误: AuthenticationError

**症状**:
```
AuthenticationError: Authentication failed: Invalid API key
```

**原因**:
- API 密钥无效或已过期
- 密钥未正确设置
- 密钥权限不足

**解决方案**:

1. **验证 API 密钥格式**:
```bash
# API 密钥应该是一个长字符串
echo $GOOGLE_API_KEY | wc -c
# 应该显示 39 或更多字符
```

2. **重新设置 API 密钥**:
```bash
# 从 Google AI Studio 获取新密钥
# https://aistudio.google.com/app/apikey

export GOOGLE_API_KEY="AIza..."
```

3. **检查密钥权限**:
- 登录 Google Cloud Console
- 确认 API 密钥已启用 Generative Language API

4. **测试密钥**:
```python
import google.generativeai as genai
genai.configure(api_key="your-key")
models = genai.list_models()
print(list(models))
```

---

## 网络问题

### 错误: ConnectionError

**症状**:
```
ConnectionError: Failed to connect to generativelanguage.googleapis.com
```

**原因**:
- 网络不可达
- 防火墙阻止
- DNS 解析失败
- 需要代理（中国大陆）

**解决方案**:

1. **测试基本连通性**:
```bash
ping google.com
curl -I https://generativelanguage.googleapis.com
```

2. **配置代理**:
```python
from src.utils.proxy import setup_proxy_preset

# 如果使用 Clash
setup_proxy_preset("clash")

# 如果使用 V2Ray
setup_proxy_preset("v2ray")
```

3. **检查 DNS**:
```bash
nslookup generativelanguage.googleapis.com
```

4. **使用自定义 DNS**:
```bash
# 临时使用 Google DNS
export DNS_SERVERS="8.8.8.8,8.8.4.4"
```

### 错误: TimeoutError

**症状**:
```
TimeoutError: request timed out after 60.0s
```

**原因**:
- 网络延迟过高
- 服务器响应慢
- 请求内容过大

**解决方案**:

1. **增加超时时间**:
```yaml
# config/api_config.yaml
google_ai:
  request:
    timeout: 120  # 增加到 120 秒
```

2. **减小请求大小**:
```python
response = await ai.chat(
    message="...",
    max_tokens=1000,  # 限制输出长度
)
```

3. **使用更快的模型**:
```python
response = await ai.chat(
    message="...",
    model="gemini-2.0-flash",  # Flash 模型更快
)
```

---

## 性能问题

### 响应时间过长

**诊断**:
```python
async with AIService() as ai:
    status = await ai.get_status()
    for provider, info in status['providers'].items():
        print(f"{provider}: {info['latency_ms']:.2f}ms")
```

**优化方案**:

1. **使用本地推理**:
```python
from src.core.base import ProviderType

response = await ai.chat(
    message="...",
    provider=ProviderType.LOCAL,
)
```

2. **启用缓存**（未来功能）

3. **使用流式输出**:
```python
from skills.google_ai import GoogleAIClient

client = GoogleAIClient()
async for chunk in client.generate_stream("..."):
    print(chunk, end="", flush=True)
```

### 内存使用过高

**诊断**:
```python
import psutil

process = psutil.Process()
print(f"内存使用: {process.memory_info().rss / 1024 / 1024:.2f} MB")
```

**优化方案**:

1. **及时关闭资源**:
```python
async with AIService() as ai:
    # 使用完毕自动关闭
    pass
```

2. **限制历史记录**:
```python
# 配置中限制历史大小
orchestrator._max_history_size = 100
```

---

## 本地推理问题

### 设备连接失败

**症状**:
```
ConnectionError: Failed to connect to Nano Banana Pro (host=localhost, port=8080)
```

**排查步骤**:

1. **确认设备已启动**:
```bash
# 检查设备服务
systemctl status nano-banana-pro
```

2. **验证端口**:
```bash
netstat -tlnp | grep 8080
curl http://localhost:8080/health
```

3. **检查防火墙**:
```bash
sudo ufw allow 8080
```

4. **使用正确的 IP**:
```python
client = NanoBananaProClient(
    host="192.168.1.100",  # 设备实际 IP
    port=8080,
)
```

### 模型加载失败

**症状**:
```
InferenceError: Failed to load model llama-7b
```

**排查步骤**:

1. **检查模型文件**:
```bash
ls -la /models/llama-7b/
```

2. **检查内存**:
```bash
free -h
```

3. **检查 GPU 内存**:
```bash
nvidia-smi
```

---

## 配置问题

### 配置文件解析错误

**症状**:
```
ConfigError: Failed to parse config file
```

**解决方案**:

1. **验证 YAML 语法**:
```python
import yaml
with open("config/api_config.yaml") as f:
    try:
        yaml.safe_load(f)
        print("YAML 语法正确")
    except yaml.YAMLError as e:
        print(f"YAML 错误: {e}")
```

2. **检查环境变量引用**:
```yaml
# 确保引用的环境变量存在
google_ai:
  api_key: ${GOOGLE_API_KEY}  # 需要设置此环境变量
```

### 模块导入错误

**症状**:
```
ModuleNotFoundError: No module named 'src'
```

**解决方案**:

1. **设置 PYTHONPATH**:
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

2. **使用开发模式安装**:
```bash
pip install -e .
```

3. **在代码中添加路径**:
```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```

---

## 日志分析

### 启用详细日志

```python
from src.utils.logging import setup_logging

setup_logging(level="DEBUG", log_format="console")
```

或环境变量:
```bash
export OPENCLAW_LOG_LEVEL=DEBUG
```

### 日志位置

- 控制台: 默认输出
- 文件: `logs/openclaw.log`（如配置）

### 常见日志模式

**正常请求**:
```
INFO  | Generating response | provider=google model=gemini-2.0-flash
INFO  | Response generated | latency_ms=1234.56 tokens=150
```

**错误请求**:
```
ERROR | API request failed | error=RateLimitError retry_after=60
WARN  | Failover triggered | from=google to=local
```

**连接问题**:
```
ERROR | Connection failed | host=localhost port=8080 error=Connection refused
DEBUG | Retry attempt | attempt=2 max_retries=3
```

---

## 获取更多帮助

如果以上方案无法解决问题：

1. **收集诊断信息**:
```bash
python diagnose.py > diagnostic_report.txt 2>&1
```

2. **提交 Issue**:
- 包含诊断报告
- 描述复现步骤
- 附上相关日志

3. **社区支持**:
- GitHub Discussions
- 技术论坛
