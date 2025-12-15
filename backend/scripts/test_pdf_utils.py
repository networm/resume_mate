#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试PDF处理工具
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.utils.pdf import pdf_processor, extract_pdf_text, extract_pdf_images, process_pdf_with_ocr

def test_pdf_processing():
    """测试PDF处理功能"""
    
    # 测试PDF文件路径
    pdf_path = "/data/langchain-project/resume_mate/backend/uploads/【西班牙语翻译实习生 _ 上海150-200元_天】罗润博 一年以内.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"PDF文件不存在: {pdf_path}")
        return
    
    print("=== PDF处理工具测试 ===")
    
    try:
        # 1. 获取PDF基本信息
        print("\n1. 获取PDF基本信息:")
        info = pdf_processor.get_pdf_info(pdf_path)
        for key, value in info.items():
            print(f"  {key}: {value}")
        
        # 2. 提取纯文本
        print("\n2. 提取纯文本:")
        text = extract_pdf_text(pdf_path)
        print(f"  文本长度: {len(text)} 字符")
        print(f"  前200字符: {text[:200]}...")
        
        # 3. 提取图片
        print("\n3. 提取图片:")
        images = extract_pdf_images(pdf_path, "test_images")
        print(f"  提取了 {len(images)} 个图片")
        for img in images:
            print(f"    图片: {img['file_path']}, 大小: {img['file_size']} bytes")
        
        # 4. 完整处理（包含OCR）
        print("\n4. 完整处理（包含OCR）:")
        full_text, images_info = process_pdf_with_ocr(pdf_path, "test_images_ocr")
        print(f"  完整文本长度: {len(full_text)} 字符")
        print(f"  处理了 {len(images_info)} 个图片")
        
        # 显示OCR结果
        for img in images_info:
            if 'ocr_text' in img and img['ocr_text']:
                print(f"    图片 {img['file_path']} OCR结果:")
                print(f"      {img['ocr_text'][:100]}...")
        
        print("\n=== 测试完成 ===")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_pdf_processing()