#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历业务逻辑服务
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Tuple, Optional

from app.models.resume import Resume
from app.models.schemas import ResumeCreate, ResumeUpdate, ResumeResponse

class ResumeService:
    """简历服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_resume(self, resume_data: ResumeCreate) -> ResumeResponse:
        """创建简历"""
        db_resume = Resume(**resume_data.model_dump())
        self.db.add(db_resume)
        self.db.commit()
        self.db.refresh(db_resume)
        return ResumeResponse.model_validate(db_resume)
    
    def get_resume(self, resume_id: int) -> Optional[ResumeResponse]:
        """获取单个简历"""
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if resume:
            return ResumeResponse.model_validate(resume)
        return None
    
    def get_resumes(self, page: int = 1, size: int = 10) -> Tuple[List[ResumeResponse], int]:
        """获取简历列表"""
        offset = (page - 1) * size
        
        # 获取总数
        total = self.db.query(Resume).count()
        
        # 获取分页数据
        resumes = self.db.query(Resume)\
            .order_by(desc(Resume.created_at))\
            .offset(offset)\
            .limit(size)\
            .all()
        
        return [ResumeResponse.model_validate(resume) for resume in resumes], total
    
    def update_resume(self, resume_id: int, resume_update: ResumeUpdate) -> Optional[ResumeResponse]:
        """更新简历"""
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            return None
        
        update_data = resume_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(resume, field, value)
        
        self.db.commit()
        self.db.refresh(resume)
        return ResumeResponse.model_validate(resume)
    
    def delete_resume(self, resume_id: int) -> bool:
        """删除简历"""
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            return False
        
        self.db.delete(resume)
        self.db.commit()
        return True
    
    def get_resume_by_filename(self, filename: str) -> Optional[ResumeResponse]:
        """根据文件名获取简历"""
        resume = self.db.query(Resume).filter(Resume.filename == filename).first()
        if resume:
            return ResumeResponse.model_validate(resume)
        return None
    
    def get_resume_by_content_hash(self, content_hash: str) -> Optional[ResumeResponse]:
        """根据内容哈希值获取简历（用于去重）"""
        resume = self.db.query(Resume).filter(Resume.content_hash == content_hash).first()
        if resume:
            return ResumeResponse.model_validate(resume)
        return None
    
    def mark_as_processed(self, resume_id: int) -> bool:
        """标记简历为已处理"""
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            return False
        
        resume.processing_status = 'completed'
        self.db.commit()
        return True
    
    def mark_as_indexed(self, resume_id: int) -> bool:
        """标记简历为已建立索引"""
        resume = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            return False
        
        resume.is_indexed = True
        self.db.commit()
        return True