"""
测试使用Google Gemini API (Nano Banana Pro) 生成泡泡玛特手办图片
"""

import os
import sys
from io import BytesIO
from datetime import datetime

try:
    from google import genai
    from google.genai.types import GenerateContentConfig, Modality
    from PIL import Image
except ImportError as e:
    print(f"缺少依赖包: {e}")
    print("请运行: pip install google-genai Pillow")
    sys.exit(1)


def generate_popmart_figure(
    prompt: str = None,
    model: str = "gemini-3-pro-image-preview",
    output_path: str = None,
    api_key: str = None
) -> str:
    """
    使用Nano Banana Pro (Gemini 3 Pro Image) 生成泡泡玛特手办图片
    
    Args:
        prompt: 自定义提示词，如果不提供则使用默认的泡泡玛特风格提示词
        model: 使用的模型名称
        output_path: 输出图片路径
        api_key: Google API密钥，如果不提供则从环境变量获取
    
    Returns:
        生成的图片保存路径
    """
    
    if api_key:
        client = genai.Client(api_key=api_key)
    else:
        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "请设置环境变量 GOOGLE_API_KEY 或 GEMINI_API_KEY，"
                "或通过参数传入 api_key"
            )
        client = genai.Client(api_key=api_key)
    
    if prompt is None:
        prompt = """
        Generate a high-quality 3D rendered Pop Mart style blind box vinyl figure.
        The figure should have:
        - Cute chibi proportions with a large head and small body
        - Big sparkling eyes with a sweet expression
        - Soft pastel colors (pink, mint, lavender)
        - Smooth matte vinyl texture
        - Standing on a simple round base
        - Studio lighting with soft shadows
        - Clean white background
        - High detail collectible figure aesthetic
        Style: Pop Mart, Molly, Dimoo, Labubu style vinyl toy
        """
    
    print(f"正在使用模型 {model} 生成图片...")
    print(f"提示词: {prompt[:100]}...")
    
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=GenerateContentConfig(
                response_modalities=[Modality.TEXT, Modality.IMAGE],
            ),
        )
        
        image_saved = False
        text_response = ""
        
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                image = Image.open(BytesIO(part.inline_data.data))
                
                if output_path is None:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    output_path = f"popmart_figure_{timestamp}.png"
                
                image.save(output_path)
                print(f"图片已保存到: {output_path}")
                image_saved = True
                
            elif part.text:
                text_response = part.text
        
        if text_response:
            print(f"模型回复: {text_response}")
        
        if not image_saved:
            print("警告: 未能生成图片")
            return None
            
        return output_path
        
    except Exception as e:
        print(f"生成图片时出错: {e}")
        raise


def main():
    """主函数"""
    print("=" * 60)
    print("泡泡玛特手办图片生成器 - 使用 Google Nano Banana Pro")
    print("=" * 60)
    
    custom_prompts = [
        """
        A cute Pop Mart style blind box figure of a little cat wearing 
        a space suit, with big starry eyes, pastel blue and white colors,
        chibi proportions, vinyl toy texture, white studio background.
        Style: Pop Mart, Molly, collectible figure
        """,
        """
        Pop Mart style vinyl figure of a kawaii panda chef holding a tiny 
        birthday cake, wearing a white chef hat, pink cheeks, big cute eyes,
        soft mint green and white color scheme, standing on a round base,
        3D rendered, studio lighting, white background.
        """,
        """
        A Pop Mart Labubu style vinyl toy figure - a fluffy bunny character
        with long ears, mischievous smile, soft lavender and cream colors,
        holding a small heart, chibi body proportions, matte vinyl texture,
        collectible blind box figure aesthetic, clean white background.
        """
    ]
    
    import argparse
    parser = argparse.ArgumentParser(description="生成泡泡玛特风格手办图片")
    parser.add_argument("--prompt", "-p", type=str, help="自定义提示词")
    parser.add_argument("--output", "-o", type=str, help="输出文件路径")
    parser.add_argument("--model", "-m", type=str, 
                       default="gemini-3-pro-image-preview",
                       help="使用的模型名称")
    parser.add_argument("--example", "-e", type=int, choices=[1, 2, 3],
                       help="使用预设示例提示词 (1-3)")
    
    args = parser.parse_args()
    
    if args.example:
        prompt = custom_prompts[args.example - 1]
    else:
        prompt = args.prompt
    
    try:
        result = generate_popmart_figure(
            prompt=prompt,
            model=args.model,
            output_path=args.output
        )
        
        if result:
            print("\n✅ 成功生成泡泡玛特手办图片!")
            print(f"📁 保存位置: {result}")
        else:
            print("\n❌ 生成失败")
            sys.exit(1)
            
    except ValueError as e:
        print(f"\n❌ 配置错误: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 运行错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
