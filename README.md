# 泡泡玛特手办图片生成器

使用 Google Gemini API (Nano Banana Pro) 生成泡泡玛特风格的手办图片。

## 🎨 功能特性

- 使用 Google Gemini 3 Pro Image (Nano Banana Pro) 模型生成高质量图片
- 支持自定义提示词
- 内置3种预设的泡泡玛特风格提示词
- 支持多种输出格式

## 📦 安装

```bash
# 安装依赖
pip install -r requirements.txt
```

## 🔑 配置API密钥

需要设置 Google API 密钥：

```bash
# 方式1: 设置环境变量
export GOOGLE_API_KEY="your-api-key-here"

# 或者
export GEMINI_API_KEY="your-api-key-here"
```

**获取API密钥：**
1. 访问 [Google AI Studio](https://aistudio.google.com/)
2. 创建新项目或选择现有项目
3. 生成 API 密钥

**Cloud Agent 用户：**
在 Cursor Dashboard (Cloud Agents > Secrets) 中添加 `GOOGLE_API_KEY` 或 `GEMINI_API_KEY`。

## 🚀 使用方法

### 使用预设示例生成

```bash
# 使用示例1: 穿太空服的猫咪
python3 generate_popmart.py --example 1

# 使用示例2: 熊猫厨师
python3 generate_popmart.py --example 2

# 使用示例3: Labubu风格兔子
python3 generate_popmart.py --example 3
```

### 使用默认提示词生成

```bash
python3 generate_popmart.py
```

### 自定义提示词

```bash
python3 generate_popmart.py --prompt "A cute Pop Mart style figure of a little dinosaur with rainbow colors"
```

### 指定输出路径

```bash
python3 generate_popmart.py --output my_figure.png
```

### 完整参数说明

```bash
python3 generate_popmart.py --help

选项:
  -h, --help            显示帮助信息
  --prompt, -p          自定义提示词
  --output, -o          输出文件路径
  --model, -m           使用的模型名称 (默认: gemini-3-pro-image-preview)
  --example, -e {1,2,3} 使用预设示例提示词
```

## 🎭 预设示例

1. **太空猫咪** - 穿着太空服的可爱猫咪，大大的星星眼，蓝白配色
2. **熊猫厨师** - 戴着厨师帽、端着生日蛋糕的可爱熊猫
3. **Labubu兔子** - 长耳朵毛绒兔子，薰衣草色，拿着小爱心

## 📝 代码示例

```python
from generate_popmart import generate_popmart_figure

# 使用默认提示词生成
output_path = generate_popmart_figure()

# 使用自定义提示词
output_path = generate_popmart_figure(
    prompt="A cute Pop Mart unicorn with pastel rainbow mane",
    output_path="unicorn.png"
)
```

## 🔧 支持的模型

- `gemini-3-pro-image-preview` - Nano Banana Pro (默认)
- `gemini-3.1-flash-image` - Nano Banana 2 (更快)

## 📄 许可证

MIT License
