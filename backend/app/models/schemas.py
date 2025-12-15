#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pydantic数据模式
"""

from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

class ResumeBase(BaseModel):
    """简历基础模式"""
    title: str
    filename: str
    file_path: str
    file_size: Optional[int] = None
    file_type: Optional[str] = None

class ResumeCreate(ResumeBase):
    """创建简历模式"""
    pass

class ResumeUpdate(BaseModel):
    """更新简历模式"""
    title: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None
    skills: Optional[str] = None

class ResumeResponse(ResumeBase):
    """简历响应模式"""
    id: int
    content: Optional[str] = None
    summary: Optional[str] = None
    content_hash: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None
    skills: Optional[str] = None
    processing_status: str = "pending"
    is_indexed: bool = False
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class ResumeList(BaseModel):
    """简历列表模式"""
    resumes: List[ResumeResponse]
    total: int
    page: int
    size: int

class SearchRequest(BaseModel):
    """搜索请求模式"""
    query: str
    limit: int = 10
    filters: Optional[dict] = None

class SearchResult(BaseModel):
    """搜索结果模式"""
    resume_id: int
    title: str
    content: str
    score: float
    metadata: Optional[dict] = None

class SearchResponse(BaseModel):
    """搜索响应模式"""
    results: List[SearchResult]
    total: int
    query: str

# 对话相关数据模型
class ChatMessage(BaseModel):
    """对话消息模式"""
    id: Optional[str] = None
    role: str  # "user" 或 "assistant"
    content: str
    timestamp: Optional[datetime] = None
    sources: Optional[List[dict]] = None  # 消息来源信息
    
    class Config:
        from_attributes = True

class ChatSessionBase(BaseModel):
    """对话会话基础模式"""
    title: Optional[str] = None
    description: Optional[str] = None

class ChatSessionCreate(ChatSessionBase):
    """创建对话会话模式"""
    pass

class ChatSessionResponse(ChatSessionBase):
    """对话会话响应模式"""
    id: str
    user_id: Optional[str] = None
    messages: List[ChatMessage] = []
    created_at: datetime
    updated_at: Optional[datetime] = None
    is_active: bool = True
    
    class Config:
        from_attributes = True

class ChatMessageRequest(BaseModel):
    """发送消息请求模式"""
    content: str
    session_id: Optional[str] = None

class ChatMessageResponse(BaseModel):
    """消息响应模式"""
    message: ChatMessage
    session_id: str
    sources: Optional[List[dict]] = None

class ChatSessionList(BaseModel):
    """对话会话列表模式"""
    sessions: List[ChatSessionResponse]
    total: int
    page: int
    size: int

# BOSS招聘相关数据模型
class BOSSResumeBase(BaseModel):
    """BOSS简历基础模式"""
    boss_resume_id: str
    candidate_name: Optional[str] = None
    position: Optional[str] = None
    boss_url: Optional[str] = None
    raw_data: Optional[dict] = None

class BOSSResumeCreate(BOSSResumeBase):
    """创建BOSS简历模式"""
    pass

class BOSSResumeResponse(BOSSResumeBase):
    """BOSS简历响应模式"""
    id: int
    resume_id: Optional[int] = None
    sync_status: str = "pending"
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class BOSSInteractionBase(BaseModel):
    """BOSS互动基础模式"""
    interaction_type: str
    content: Optional[str] = None
    ai_decision: Optional[str] = None
    result: Optional[dict] = None

class BOSSInteractionCreate(BOSSInteractionBase):
    """创建BOSS互动模式"""
    boss_resume_id: int

class BOSSInteractionResponse(BOSSInteractionBase):
    """BOSS互动响应模式"""
    id: int
    boss_resume_id: int
    executed_at: Optional[datetime] = None
    status: str = "pending"
    created_at: datetime
    
    class Config:
        from_attributes = True

class BOSSDailyReportBase(BaseModel):
    """BOSS每日报告基础模式"""
    report_date: str
    summary: Optional[str] = None
    insights: Optional[str] = None
    recommendations: Optional[str] = None

class BOSSDailyReportCreate(BOSSDailyReportBase):
    """创建BOSS每日报告模式"""
    pass

class BOSSDailyReportResponse(BOSSDailyReportBase):
    """BOSS每日报告响应模式"""
    id: int
    total_resumes: int = 0
    total_interactions: int = 0
    total_messages: int = 0
    total_replies: int = 0
    report_content: Optional[dict] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class BOSSSearchRequest(BaseModel):
    """BOSS搜索请求模式"""
    keywords: str
    filters: Optional[dict] = None
    limit: int = 20

class BOSSSearchResponse(BaseModel):
    """BOSS搜索响应模式"""
    resumes: List[BOSSResumeResponse]
    total: int
    query: str