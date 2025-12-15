#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识库管理API
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.services.knowledge_service import KnowledgeService
from app.models.schemas import ResumeResponse

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/index/{resume_id}")
async def index_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """为简历建立向量索引"""
    try:
        knowledge_service = KnowledgeService()
        success = await knowledge_service.index_resume(resume_id, db)
        
        if not success:
            raise HTTPException(status_code=404, detail="简历不存在或处理失败")
        
        return {"message": "简历索引建立成功"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/index-all")
async def index_all_resumes(
    db: Session = Depends(get_db)
):
    """为所有简历建立向量索引（异步后台任务）"""
    try:
        import asyncio
        
        # 创建知识库服务实例
        knowledge_service = KnowledgeService()
        
        # 启动后台异步任务
        asyncio.create_task(knowledge_service.index_all_resumes_async(db))
        
        return {"message": "批量建立索引任务已启动，正在后台处理中"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/index/{resume_id}")
async def remove_resume_index(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """删除简历的向量索引"""
    try:
        knowledge_service = KnowledgeService()
        success = await knowledge_service.remove_resume_index(resume_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="简历索引不存在")
        
        return {"message": "简历索引删除成功"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_knowledge_stats(
    db: Session = Depends(get_db)
):
    """获取知识库统计信息"""
    try:
        logger.info("开始获取知识库统计信息")
        knowledge_service = KnowledgeService()
        logger.info("KnowledgeService 初始化成功")
        stats = await knowledge_service.get_stats(db)
        logger.info(f"获取统计信息成功: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"获取知识库统计信息失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))