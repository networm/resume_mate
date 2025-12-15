#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOSS招聘相关数据模型
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Date
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class BOSSResume(Base):
    """BOSS简历模型"""
    __tablename__ = "boss_resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    boss_resume_id = Column(String(100), unique=True, nullable=False, comment="BOSS平台简历ID")
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True, comment="关联现有简历表")
    candidate_name = Column(String(100), comment="候选人姓名")
    position = Column(String(200), comment="应聘职位")
    boss_url = Column(String(500), comment="BOSS简历链接")
    raw_data = Column(JSON, comment="JSON格式原始数据")
    sync_status = Column(String(20), default='pending', comment="同步状态: pending/synced/failed")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment="更新时间")
    
    # 关联关系
    resume = relationship("Resume", backref="boss_resumes")
    interactions = relationship("BOSSInteraction", back_populates="boss_resume", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<BOSSResume(id={self.id}, candidate_name='{self.candidate_name}')>"

class BOSSInteraction(Base):
    """BOSS互动记录模型"""
    __tablename__ = "boss_interactions"
    
    id = Column(Integer, primary_key=True, index=True)
    boss_resume_id = Column(Integer, ForeignKey("boss_resumes.id"), nullable=False, comment="关联BOSS简历")
    interaction_type = Column(String(20), nullable=False, comment="互动类型: view/message/reply/search")
    content = Column(Text, comment="互动内容")
    ai_decision = Column(Text, comment="AI决策依据")
    executed_at = Column(DateTime(timezone=True), comment="执行时间")
    result = Column(JSON, comment="执行结果")
    status = Column(String(20), default='pending', comment="状态: pending/success/failed")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    # 关联关系
    boss_resume = relationship("BOSSResume", back_populates="interactions")
    
    def __repr__(self):
        return f"<BOSSInteraction(id={self.id}, type='{self.interaction_type}')>"

class BOSSDailyReport(Base):
    """BOSS每日报告模型"""
    __tablename__ = "boss_daily_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    report_date = Column(Date, nullable=False, unique=True, comment="报告日期")
    total_resumes = Column(Integer, default=0, comment="当日获取简历数")
    total_interactions = Column(Integer, default=0, comment="当日互动数")
    total_messages = Column(Integer, default=0, comment="当日消息数")
    total_replies = Column(Integer, default=0, comment="当日回复数")
    summary = Column(Text, comment="AI生成的总结")
    insights = Column(Text, comment="AI生成的洞察")
    recommendations = Column(Text, comment="AI建议")
    report_content = Column(JSON, comment="完整报告内容")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    def __repr__(self):
        return f"<BOSSDailyReport(id={self.id}, date='{self.report_date}')>"
