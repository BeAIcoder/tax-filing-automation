#!/usr/bin/env python3
"""生成应用图标各尺寸版本"""
from PIL import Image, ImageDraw, ImageFont
import os


def create_icon(size, output_path):
    """创建指定尺寸的图标"""
    img = Image.new('RGBA', (size, size), (37, 99, 235, 255))
    draw = ImageDraw.Draw(img)
    
    # 绘制简单的"税"字背景
    try:
        font_size = int(size * 0.5)
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", font_size)
    except:
        font = ImageFont.load_default()
    
    text = "税"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (size - text_width) // 2
    y = (size - text_height) // 2 - bbox[1]
    
    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)
    
    # 保存
    img.save(output_path)
    print(f"生成图标: {output_path}")


def main():
    sizes = {
        'icon.png': 512,
        'icon-48.png': 48,
        'icon-72.png': 72,
        'icon-96.png': 96,
        'icon-144.png': 144,
        'icon-192.png': 192,
    }
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    for filename, size in sizes.items():
        output_path = os.path.join(script_dir, filename)
        create_icon(size, output_path)
    
    print("所有图标生成完成!")


if __name__ == "__main__":
    main()
