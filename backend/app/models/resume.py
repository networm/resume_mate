#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历数据模型
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.sql import func
from app.core.database import Base

class Resume(Base):
    """简历模型"""
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, comment="简历标题")
    filename = Column(String(255), nullable=False, comment="文件名")
    file_path = Column(String(500), nullable=False, comment="文件路径")
    file_size = Column(Integer, comment="文件大小（字节）")
    file_type = Column(String(50), comment="文件类型")
    
    # 简历内容
    content = Column(Text, comment="简历文本内容")
    summary = Column(Text, comment="简历摘要")
    content_hash = Column(String(64), index=True, comment="内容哈希值，用于去重")
    
    # 提取的关键信息
    name = Column(String(100), comment="姓名")
    email = Column(String(100), comment="邮箱")
    phone = Column(String(20), comment="电话")
    education = Column(Text, comment="教育背景")
    experience = Column(Text, comment="工作经历")
    skills = Column(Text, comment="技能")
    
    # 元数据
    processing_status = Column(String(20), default='pending', comment="处理状态: pending-未处理, processing-处理中, failed-已失败, completed-已处理")
    is_indexed = Column(Boolean, default=False, comment="是否已建立索引")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment="更新时间")
    
    def __repr__(self):
        return f"<Resume(id={self.id}, title='{self.title}')>"