# OpenClaw AI Assistant

基于OpenClaw框架的AI助手项目。

## 🚀 功能特性
- AI技能管理
- 多模型支持（Gemini, OpenAI等）
- 自动化工作流程
- 国内网络优化

---

## 📦 安装步骤

### 环境要求

- Python 3.8+
- pip 或 conda 包管理器
- Git

### 方式一：使用 pip 安装

```bash
# 1. 克隆项目
git clone https://github.com/936210568-netizen/openclaw.git
cd openclaw

# 2. 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Linux/macOS:
source venv/bin/activate
# Windows:
# venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 安装项目（开发模式）
pip install -e .
```

### 方式二：使用 conda 安装

```bash
# 1. 克隆项目
git clone https://github.com/936210568-netizen/openclaw.git
cd openclaw

# 2. 创建 conda 环境
conda create -n openclaw python=3.10
conda activate openclaw

# 3. 安装依赖
pip install -r requirements.txt
```

### 方式三：使用 Docker 安装

```bash
# 1. 构建镜像
docker build -t openclaw-assistant .

# 2. 运行容器
docker run -it --env-file .env openclaw-assistant
```

---

## ⚙️ 配置说明

### 基础配置

在项目根目录创建 `.env` 文件：

```bash
# 复制示例配置文件
cp .env.example .env
```

编辑 `.env` 文件，配置以下内容：

```bash
# ============ API 密钥配置 ============
# OpenAI API 密钥
OPENAI_API_KEY=sk-your-openai-api-key

# Gemini API 密钥
GEMINI_API_KEY=your-gemini-api-key

# 默认使用的模型
DEFAULT_MODEL=gpt-4

# ============ 日志配置 ============
LOG_LEVEL=INFO
LOG_FILE=logs/openclaw.log
```

### 🌐 国内网络代理配置

由于网络环境限制，国内用户可能需要配置代理才能正常访问 OpenAI、Gemini 等服务。

#### 方式一：使用环境变量配置代理

在 `.env` 文件中添加：

```bash
# HTTP 代理配置
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890

# 或者使用 SOCKS5 代理
# HTTP_PROXY=socks5://127.0.0.1:1080
# HTTPS_PROXY=socks5://127.0.0.1:1080

# 不需要代理的地址（可选）
NO_PROXY=localhost,127.0.0.1,192.168.0.0/16
```

#### 方式二：使用 API 代理服务

如果你使用的是第三方 API 代理服务（如 API2D、OpenAI-SB 等），可以配置自定义 API 地址：

```bash
# 自定义 OpenAI API 地址
OPENAI_API_BASE=https://api.openai-proxy.com/v1

# 自定义 Gemini API 地址
GEMINI_API_BASE=https://gemini-proxy.example.com
```

#### 方式三：代码中配置代理

```python
import os
import httpx

# 设置代理
os.environ["HTTP_PROXY"] = "http://127.0.0.1:7890"
os.environ["HTTPS_PROXY"] = "http://127.0.0.1:7890"

# 或者使用 httpx 客户端配置
proxy_client = httpx.Client(
    proxies={
        "http://": "http://127.0.0.1:7890",
        "https://": "http://127.0.0.1:7890",
    }
)
```

#### 常用代理软件端口参考

| 软件 | HTTP 代理端口 | SOCKS5 代理端口 |
|------|---------------|-----------------|
| Clash | 7890 | 7891 |
| V2Ray | 10809 | 10808 |
| Shadowsocks | 1080 | 1080 |
| Surge | 6152 | 6153 |

---

## 📝 使用示例

### 基础使用

```python
from openclaw import Assistant

# 初始化助手
assistant = Assistant(model="gpt-4")

# 发送消息并获取回复
response = assistant.chat("你好，请介绍一下自己")
print(response)
```

### 使用不同的模型

```python
from openclaw import Assistant

# 使用 Gemini 模型
gemini_assistant = Assistant(model="gemini-pro")
response = gemini_assistant.chat("用Python写一个快速排序算法")
print(response)

# 使用 OpenAI GPT-4
openai_assistant = Assistant(model="gpt-4")
response = openai_assistant.chat("解释一下什么是递归")
print(response)
```

### 技能管理

```python
from openclaw import Assistant, Skill

# 定义自定义技能
class CodeReviewSkill(Skill):
    name = "code_review"
    description = "审查代码并提供改进建议"
    
    def execute(self, code: str) -> str:
        # 技能逻辑
        return self.assistant.chat(f"请审查以下代码并给出改进建议：\n{code}")

# 注册技能
assistant = Assistant()
assistant.register_skill(CodeReviewSkill())

# 使用技能
result = assistant.use_skill("code_review", code="""
def hello(name):
    print("Hello " + name)
""")
print(result)
```

### 流式输出

```python
from openclaw import Assistant

assistant = Assistant(model="gpt-4")

# 流式输出回复
for chunk in assistant.chat_stream("写一首关于春天的诗"):
    print(chunk, end="", flush=True)
```

### 多轮对话

```python
from openclaw import Assistant, Conversation

# 创建对话
conversation = Conversation()
assistant = Assistant(model="gpt-4", conversation=conversation)

# 多轮对话
response1 = assistant.chat("我想学习Python编程")
print(f"助手: {response1}")

response2 = assistant.chat("有什么好的学习资源推荐吗？")
print(f"助手: {response2}")

response3 = assistant.chat("请给我一个入门练习题")
print(f"助手: {response3}")

# 查看对话历史
print(conversation.history)
```

### 异步调用

```python
import asyncio
from openclaw import AsyncAssistant

async def main():
    assistant = AsyncAssistant(model="gpt-4")
    
    # 并发发送多个请求
    tasks = [
        assistant.chat_async("什么是机器学习？"),
        assistant.chat_async("什么是深度学习？"),
        assistant.chat_async("什么是强化学习？"),
    ]
    
    responses = await asyncio.gather(*tasks)
    for i, response in enumerate(responses, 1):
        print(f"回答 {i}: {response}\n")

asyncio.run(main())
```

---

## ❓ 常见问题解答

### Q1: 安装时出现 `pip install` 失败怎么办？

**A:** 尝试以下解决方案：

```bash
# 升级 pip
pip install --upgrade pip

# 使用国内镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 如果某个包安装失败，尝试单独安装
pip install package_name -i https://mirrors.aliyun.com/pypi/simple/
```

### Q2: 出现 `Connection Error` 或 `Timeout` 错误？

**A:** 这通常是网络问题导致的，请检查：

1. 确认代理配置正确
2. 测试代理是否可用：
   ```bash
   curl -x http://127.0.0.1:7890 https://api.openai.com
   ```
3. 检查防火墙设置
4. 尝试使用 API 代理服务

### Q3: 出现 `API Key Invalid` 错误？

**A:** 请检查以下事项：

1. 确认 API 密钥正确无误
2. 检查 `.env` 文件是否被正确加载
3. 确认 API 密钥没有过期或被撤销
4. 检查账户余额是否充足

```python
# 验证 API 密钥是否正确加载
import os
print(os.getenv("OPENAI_API_KEY"))  # 应该输出你的 API 密钥
```

### Q4: 如何切换不同的模型？

**A:** 可以通过以下方式切换：

```python
# 方式一：初始化时指定
assistant = Assistant(model="gpt-3.5-turbo")

# 方式二：动态切换
assistant.set_model("gemini-pro")

# 方式三：修改环境变量
# 在 .env 文件中设置 DEFAULT_MODEL=gpt-4
```

### Q5: 如何处理 Rate Limit 错误？

**A:** 当请求过于频繁时会触发速率限制：

```python
from openclaw import Assistant
import time

assistant = Assistant(
    model="gpt-4",
    retry_times=3,           # 重试次数
    retry_delay=1.0,         # 重试间隔（秒）
    rate_limit_per_minute=60 # 每分钟请求限制
)

# 或者手动处理
try:
    response = assistant.chat("你好")
except RateLimitError:
    time.sleep(60)  # 等待一分钟后重试
    response = assistant.chat("你好")
```

### Q6: 如何保存和加载对话历史？

**A:**

```python
from openclaw import Assistant, Conversation

# 创建对话
conversation = Conversation()
assistant = Assistant(conversation=conversation)

# 进行对话
assistant.chat("你好")
assistant.chat("今天天气怎么样？")

# 保存对话历史
conversation.save("conversation_history.json")

# 加载对话历史
new_conversation = Conversation.load("conversation_history.json")
new_assistant = Assistant(conversation=new_conversation)
```

### Q7: 在服务器上运行时如何后台执行？

**A:**

```bash
# 使用 nohup
nohup python main.py > output.log 2>&1 &

# 使用 screen
screen -S openclaw
python main.py
# 按 Ctrl+A+D 分离会话

# 使用 tmux
tmux new -s openclaw
python main.py
# 按 Ctrl+B+D 分离会话
```

### Q8: 如何贡献代码？

**A:** 欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'Add some feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

## 🤝 联系我们

如有问题或建议，请通过以下方式联系：

- 提交 [Issue](https://github.com/936210568-netizen/openclaw/issues)
- 发送邮件至：936210568@qq.com
