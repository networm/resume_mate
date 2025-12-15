#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用配置
所有配置项都可以通过环境变量或.env文件设置
"""

import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator

class Settings(BaseSettings):
    """应用设置"""
    
    # 应用配置
    APP_NAME: str = Field(default="Resume Mate", description="应用名称")
    APP_VERSION: str = Field(default="1.0.0", description="应用版本")
    DEBUG: bool = Field(default=False, description="调试模式")
    SECRET_KEY: str = Field(default="your-secret-key-here-change-in-production", description="应用密钥")
    
    # 数据库配置
    DATABASE_URL: str = Field(
        default="sqlite:///./resume_mate.db",
        description="数据库连接URL，支持SQLite、PostgreSQL、MySQL"
    )
    
    # SiliconFlow API配置（必须配置）
    SILICONFLOW_API_KEY: str = Field(
        default="",
        description="SiliconFlow API密钥，必须配置"
    )
    SILICONFLOW_BASE_URL: str = Field(
        default="https://api.siliconflow.cn/v1",
        description="SiliconFlow API基础URL"
    )
    
    # 文件上传配置
    UPLOAD_DIR: str = Field(
        default="./uploads",
        description="文件上传目录"
    )
    MAX_FILE_SIZE: int = Field(
        default=10485760,  # 10MB
        description="最大文件大小（字节）"
    )
    
    # 向量数据库配置
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default="./chroma_db",
        description="ChromaDB持久化目录"
    )
    
    # 支持的文件类型
    ALLOWED_EXTENSIONS: List[str] = Field(
        default=[".pdf", ".doc", ".docx", ".txt"],
        description="允许上传的文件类型"
    )
    
    # 服务器配置
    HOST: str = Field(
        default="0.0.0.0",
        description="服务器监听地址"
    )
    PORT: int = Field(
        default=7880,
        description="服务器监听端口"
    )
    RELOAD: bool = Field(
        default=False,
        description="是否启用热重载（开发模式）"
    )
    
    # 日志配置
    LOG_DIR: str = Field(
        default="./logs",
        description="日志文件目录"
    )
    LOG_LEVEL: str = Field(
        default="INFO",
        description="日志级别：DEBUG, INFO, WARNING, ERROR, CRITICAL"
    )
    
    @field_validator('SILICONFLOW_API_KEY')
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """验证API密钥是否配置"""
        if not v or v == "":
            import warnings
            warnings.warn(
                "SILICONFLOW_API_KEY未配置，请设置环境变量或在.env文件中配置",
                UserWarning
            )
        return v
    
    @field_validator('ALLOWED_EXTENSIONS', mode='before')
    @classmethod
    def parse_extensions(cls, v):
        """解析文件扩展名列表"""
        if isinstance(v, str):
            # 从环境变量读取时可能是逗号分隔的字符串
            return [ext.strip() for ext in v.split(',') if ext.strip()]
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        # 允许从环境变量读取配置
        extra = "ignore"

# 创建全局设置实例
settings = Settings()