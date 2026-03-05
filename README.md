# OpenClaw AI Assistant

基于 OpenClaw 框架的 AI 助手项目，支持 Google Generative AI 和 Nano Banana Pro 本地推理。

## 🚀 功能特性

- **多提供者支持**: Google AI (Gemini) + 本地推理 (Nano Banana Pro)
- **智能路由**: 根据任务类型自动选择最佳 AI 提供者
- **故障转移**: 自动故障转移和重试机制
- **统一接口**: 简洁的高级 API，支持对话、代码生成、翻译等
- **灵活配置**: YAML 配置文件 + 环境变量支持
- **代理支持**: 内置代理配置，适合中国大陆用户
- **性能监控**: 请求统计和性能指标

## 📦 安装

### 快速安装

```bash
# 克隆项目
git clone https://github.com/936210568-netizen/openclaw.git
cd openclaw

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# .\venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 设置 API 密钥
export GOOGLE_API_KEY="your-api-key"
```

### 开发模式安装

```bash
pip install -e ".[dev]"
```

### 包含本地推理支持

```bash
pip install -e ".[local]"
```

## 🎯 快速开始

### 基础使用

```python
import asyncio
from src.api.service import AIService

async def main():
    async with AIService() as ai:
        # 简单对话
        response = await ai.chat("你好！请介绍一下你自己。")
        print(response.content)

asyncio.run(main())
```

### 代码生成

```python
async with AIService() as ai:
    response = await ai.generate_code(
        description="计算斐波那契数列的第n项",
        language="python",
    )
    print(response.content)
```

### 带系统提示的对话

```python
async with AIService() as ai:
    response = await ai.chat(
        message="什么是机器学习？",
        system_prompt="你是一个儿童教育专家，用简单的语言解释概念。",
        temperature=0.8,
    )
    print(response.content)
```

### 使用特定提供者

```python
from src.core.base import ProviderType

async with AIService() as ai:
    # 强制使用 Google AI
    response = await ai.chat(
        message="Hello!",
        provider=ProviderType.GOOGLE,
    )
    
    # 强制使用本地推理
    response = await ai.chat(
        message="Hello!",
        provider=ProviderType.LOCAL,
    )
```

## 📁 项目结构

```
openclaw/
├── skills/
│   ├── google_ai/           # Google AI 技能模块
│   │   ├── __init__.py
│   │   ├── client.py        # Google AI 客户端
│   │   └── provider.py      # Google AI 提供者
│   ├── local_ai/            # 本地 AI 技能模块
│   │   ├── __init__.py
│   │   ├── client.py        # Nano Banana Pro 客户端
│   │   └── provider.py      # 本地 AI 提供者
│   └── ai_orchestrator/     # AI 服务编排器
│       ├── __init__.py
│       ├── orchestrator.py  # 编排器核心
│       └── router.py        # 智能路由器
├── config/
│   ├── api_config.yaml      # API 配置
│   ├── model_config.yaml    # 模型配置
│   └── proxy_config.yaml    # 代理配置
├── src/
│   ├── core/                # 核心模块
│   │   ├── __init__.py
│   │   ├── base.py          # 基础类定义
│   │   ├── config.py        # 配置管理
│   │   └── exceptions.py    # 自定义异常
│   ├── api/                 # 高级 API
│   │   └── service.py       # AI 服务接口
│   └── utils/               # 工具函数
│       ├── logging.py       # 日志工具
│       └── proxy.py         # 代理工具
├── examples/                # 使用示例
│   ├── basic_usage.py       # 基础使用示例
│   ├── google_ai_example.py # Google AI 示例
│   ├── local_ai_example.py  # 本地 AI 示例
│   └── orchestrator_example.py  # 编排器示例
├── tests/                   # 测试用例
├── docs/                    # 文档
│   ├── API_REFERENCE.md     # API 参考
│   ├── DEPLOYMENT.md        # 部署指南
│   └── TROUBLESHOOTING.md   # 故障排除
├── requirements.txt         # 依赖列表
├── setup.py                 # 安装配置
├── pyproject.toml           # 项目配置
└── README.md                # 项目说明
```

## ⚙️ 配置

### 环境变量

| 变量名 | 描述 | 必需 |
|--------|------|------|
| `GOOGLE_API_KEY` | Google AI API 密钥 | 是 |
| `NANO_BANANA_HOST` | Nano Banana Pro 地址 | 否 |
| `NANO_BANANA_PORT` | Nano Banana Pro 端口 | 否 |

### 代理配置（中国大陆用户）

```python
from src.utils.proxy import setup_proxy_preset

# 使用 Clash 代理
setup_proxy_preset("clash")

# 使用 V2Ray 代理
setup_proxy_preset("v2ray")
```

或在配置文件中：

```yaml
# config/proxy_config.yaml
proxy:
  enabled: true
  http_proxy: "http://127.0.0.1:7890"
  https_proxy: "http://127.0.0.1:7890"
```

## 🔧 路由策略

| 策略 | 描述 |
|------|------|
| `AUTO` | 自动选择最佳提供者（默认） |
| `COST_OPTIMIZED` | 优先本地推理，降低成本 |
| `QUALITY_OPTIMIZED` | 优先云端 API，提高质量 |
| `SPEED_OPTIMIZED` | 选择延迟最低的提供者 |
| `LOCAL_FIRST` | 始终优先本地 |
| `CLOUD_FIRST` | 始终优先云端 |

```python
from skills.ai_orchestrator import RoutingStrategy

ai = AIService(strategy=RoutingStrategy.COST_OPTIMIZED)
```

## 🧪 测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_config.py -v

# 带覆盖率报告
pytest tests/ --cov=src --cov-report=term-missing
```

## 📚 示例

运行示例脚本：

```bash
# 基础使用示例
python examples/basic_usage.py

# Google AI 示例
python examples/google_ai_example.py

# 本地 AI 示例
python examples/local_ai_example.py

# 编排器示例
python examples/orchestrator_example.py
```

## 📖 文档

- [API 参考](docs/API_REFERENCE.md)
- [部署指南](docs/DEPLOYMENT.md)
- [故障排除](docs/TROUBLESHOOTING.md)

## 🤝 贡献

欢迎贡献代码和提出建议！

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

## 🙏 致谢

- [Google Generative AI](https://ai.google.dev/)
- [OpenClaw Framework](https://github.com/openclaw)
