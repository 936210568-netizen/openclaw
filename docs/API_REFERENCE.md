# OpenClaw AI API 参考文档

本文档详细介绍了 OpenClaw AI 的所有 API 接口。

## 目录

- [AIService](#aiservice)
- [GoogleAIClient](#googleaiclient)
- [NanoBananaProClient](#nanobananaproclient)
- [AIOrchestrator](#aiorchestrator)
- [数据类型](#数据类型)
- [异常处理](#异常处理)

---

## AIService

`AIService` 是最高级别的 API，提供简单易用的接口。

### 初始化

```python
from src.api.service import AIService

# 默认配置
ai = AIService()

# 自定义配置
ai = AIService(
    config=config,                    # 自定义配置对象
    strategy=RoutingStrategy.AUTO,    # 路由策略
    setup_logging=True,               # 是否设置日志
    setup_proxy=True,                 # 是否设置代理
)
```

### 方法

#### chat()

与 AI 进行对话。

```python
async def chat(
    message: Union[str, List[Dict[str, str]]],
    system_prompt: Optional[str] = None,
    model: Optional[str] = None,
    provider: Optional[ProviderType] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> AIResponse
```

**参数：**
- `message`: 用户消息（字符串）或消息列表
- `system_prompt`: 系统提示（可选）
- `model`: 指定模型（可选）
- `provider`: 强制使用的提供者（可选）
- `temperature`: 采样温度（可选）
- `max_tokens`: 最大生成 token 数（可选）

**返回：** `AIResponse` 对象

**示例：**
```python
async with AIService() as ai:
    response = await ai.chat("你好！")
    print(response.content)
```

#### complete()

文本补全。

```python
async def complete(
    prompt: str,
    model: Optional[str] = None,
    provider: Optional[ProviderType] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    stop_sequences: Optional[List[str]] = None,
) -> AIResponse
```

#### generate_code()

代码生成。

```python
async def generate_code(
    description: str,
    language: str = "python",
    model: Optional[str] = None,
    provider: Optional[ProviderType] = None,
) -> AIResponse
```

#### translate()

文本翻译。

```python
async def translate(
    text: str,
    target_language: str,
    source_language: Optional[str] = None,
    model: Optional[str] = None,
) -> AIResponse
```

#### summarize()

文本摘要。

```python
async def summarize(
    text: str,
    max_length: Optional[int] = None,
    model: Optional[str] = None,
) -> AIResponse
```

#### get_status()

获取服务状态。

```python
async def get_status() -> Dict[str, Any]
```

#### list_models()

列出可用模型。

```python
async def list_models() -> Dict[str, List[str]]
```

---

## GoogleAIClient

直接与 Google Generative AI 交互的客户端。

### 初始化

```python
from skills.google_ai import GoogleAIClient

client = GoogleAIClient(
    api_key="your-api-key",    # API 密钥（可选，使用环境变量）
    config=config,              # 配置对象（可选）
)
```

### 方法

#### generate()

生成文本。

```python
async def generate(
    prompt: str,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    top_k: Optional[int] = None,
    max_output_tokens: Optional[int] = None,
    stop_sequences: Optional[List[str]] = None,
    system_instruction: Optional[str] = None,
) -> GenerationResult
```

#### chat()

多轮对话。

```python
async def chat(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    top_k: Optional[int] = None,
    max_output_tokens: Optional[int] = None,
    system_instruction: Optional[str] = None,
) -> GenerationResult
```

#### generate_stream()

流式生成。

```python
async def generate_stream(
    prompt: str,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    top_k: Optional[int] = None,
    max_output_tokens: Optional[int] = None,
) -> AsyncIterator[str]
```

#### list_models()

列出可用模型。

```python
async def list_models() -> List[str]
```

#### count_tokens()

统计 token 数量。

```python
async def count_tokens(text: str, model: Optional[str] = None) -> int
```

---

## NanoBananaProClient

与 Nano Banana Pro 本地设备交互的客户端。

### 初始化

```python
from skills.local_ai import NanoBananaProClient

client = NanoBananaProClient(
    host="localhost",    # 设备地址
    port=8080,           # 端口
    config=config,       # 配置对象（可选）
)
```

### 方法

#### health_check()

检查设备健康状态。

```python
async def health_check() -> bool
```

#### get_status()

获取设备状态。

```python
async def get_status() -> Dict[str, Any]
```

#### list_models()

列出可用模型。

```python
async def list_models() -> List[ModelInfo]
```

#### load_model()

加载模型到内存。

```python
async def load_model(model_name: str) -> bool
```

#### unload_model()

从内存卸载模型。

```python
async def unload_model(model_name: str) -> bool
```

#### generate()

生成文本。

```python
async def generate(
    prompt: str,
    model: Optional[str] = None,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    stop_sequences: Optional[List[str]] = None,
) -> LocalInferenceResult
```

#### chat()

多轮对话。

```python
async def chat(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
) -> LocalInferenceResult
```

---

## AIOrchestrator

AI 服务编排器，支持智能路由和故障转移。

### 初始化

```python
from skills.ai_orchestrator import AIOrchestrator, RoutingStrategy

orchestrator = AIOrchestrator(
    config=config,                         # 配置对象（可选）
    strategy=RoutingStrategy.AUTO,         # 路由策略
    enable_failover=True,                  # 启用故障转移
    enable_monitoring=True,                # 启用监控
)
```

### 路由策略

| 策略 | 描述 |
|------|------|
| `AUTO` | 自动选择最佳提供者 |
| `COST_OPTIMIZED` | 优先使用本地推理（降低成本） |
| `QUALITY_OPTIMIZED` | 优先使用云端 API（提高质量） |
| `SPEED_OPTIMIZED` | 优先使用延迟最低的提供者 |
| `LOCAL_FIRST` | 始终优先本地 |
| `CLOUD_FIRST` | 始终优先云端 |
| `ROUND_ROBIN` | 轮询 |

### 方法

#### generate()

统一生成接口。

```python
async def generate(
    prompt: Optional[str] = None,
    messages: Optional[List[Dict[str, str]]] = None,
    model: Optional[str] = None,
    task_type: TaskType = TaskType.TEXT_GENERATION,
    provider: Optional[ProviderType] = None,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    top_k: Optional[int] = None,
    stop_sequences: Optional[List[str]] = None,
    stream: bool = False,
    **kwargs,
) -> AIResponse
```

#### chat()

聊天接口。

```python
async def chat(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    provider: Optional[ProviderType] = None,
    **kwargs,
) -> AIResponse
```

#### complete()

补全接口。

```python
async def complete(
    prompt: str,
    model: Optional[str] = None,
    provider: Optional[ProviderType] = None,
    **kwargs,
) -> AIResponse
```

#### generate_code()

代码生成接口。

```python
async def generate_code(
    prompt: str,
    language: Optional[str] = None,
    model: Optional[str] = None,
    provider: Optional[ProviderType] = None,
    **kwargs,
) -> AIResponse
```

#### get_status()

获取编排器状态。

```python
async def get_status() -> Dict[str, Any]
```

#### list_models()

列出所有提供者的可用模型。

```python
async def list_models() -> Dict[str, List[str]]
```

---

## 数据类型

### AIRequest

AI 请求对象。

```python
@dataclass
class AIRequest:
    prompt: Optional[str] = None
    messages: Optional[List[Message]] = None
    model: Optional[str] = None
    task_type: TaskType = TaskType.TEXT_GENERATION
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None
    stop_sequences: Optional[List[str]] = None
    stream: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
```

### AIResponse

AI 响应对象。

```python
@dataclass
class AIResponse:
    content: str                           # 生成的内容
    model: str                             # 使用的模型
    provider: ProviderType                 # 使用的提供者
    usage: Optional[TokenUsage] = None     # Token 使用情况
    finish_reason: Optional[str] = None    # 结束原因
    request_id: str = ""                   # 请求 ID
    response_id: str = ...                 # 响应 ID
    created_at: datetime = ...             # 创建时间
    latency_ms: Optional[float] = None     # 延迟（毫秒）
    metadata: Dict[str, Any] = ...         # 元数据
```

### TokenUsage

Token 使用情况。

```python
@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
```

### ProviderType

提供者类型枚举。

```python
class ProviderType(str, Enum):
    GOOGLE = "google"
    LOCAL = "local"
    AUTO = "auto"
```

### TaskType

任务类型枚举。

```python
class TaskType(str, Enum):
    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    MULTIMODAL = "multimodal"
    SPEECH_TO_TEXT = "speech_to_text"
    TRANSLATION = "translation"
```

---

## 异常处理

### 异常层级

```
OpenClawError
├── ConfigError
├── APIError
│   ├── RateLimitError
│   └── AuthenticationError
├── ConnectionError
├── ModelNotFoundError
├── InferenceError
└── TimeoutError
```

### 使用示例

```python
from src.core.exceptions import APIError, RateLimitError, AuthenticationError

try:
    response = await ai.chat("Hello")
except AuthenticationError as e:
    print(f"认证失败: {e}")
except RateLimitError as e:
    print(f"请求过于频繁，请 {e.retry_after} 秒后重试")
except APIError as e:
    print(f"API 错误: {e}, 状态码: {e.status_code}")
```
