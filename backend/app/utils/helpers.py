#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
辅助工具函数
"""

import os
import hashlib
import uuid
from pathlib import Path
from typing import Optional

def generate_unique_filename(original_filename: str) -> str:
    """生成唯一文件名"""
    file_ext = Path(original_filename).suffix
    unique_id = str(uuid.uuid4())
    return f"{unique_id}{file_ext}"

def get_file_hash(file_path: str) -> str:
    """计算文件MD5哈希值"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def ensure_directory_exists(directory: str) -> None:
    """确保目录存在"""
    Path(directory).mkdir(parents=True, exist_ok=True)

def get_file_size_mb(file_path: str) -> float:
    """获取文件大小（MB）"""
    size_bytes = os.path.getsize(file_path)
    return size_bytes / (1024 * 1024)

def is_valid_file_type(filename: str, allowed_extensions: list) -> bool:
    """检查文件类型是否有效"""
    file_ext = Path(filename).suffix.lower()
    return file_ext in allowed_extensions

def clean_filename(filename: str) -> str:
    """清理文件名，移除特殊字符"""
    import re
    # 移除或替换特殊字符
    cleaned = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # 移除多余的空格和点
    cleaned = re.sub(r'\s+', '_', cleaned)
    cleaned = cleaned.strip('._')
    return cleaned