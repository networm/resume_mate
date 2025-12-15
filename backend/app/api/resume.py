#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历管理API
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
import asyncio
import hashlib
from pathlib import Path
import aiofiles

from app.core.logger import get_api_logger, log_error

from app.core.database import get_db
from app.models.resume import Resume
from app.models.schemas import ResumeResponse, ResumeCreate, ResumeUpdate, ResumeList
from app.services.resume_service import ResumeService
from app.services.file_processor import FileProcessor
from app.core.config import settings

router = APIRouter()

@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    title: str = Form(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db)
):
    """上传简历文件"""
    logger = get_api_logger()
    try:
        # 记录请求参数
        logger.info("=== 简历上传请求开始 ===")
        logger.info(f"收到上传请求 - 简历标题: {title}")
        
        # 检查文件类型
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            logger.warning(f"不支持的文件类型: {file_ext}")
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型: {file_ext}"
            )
        
        # 检查文件大小
        if file.size > settings.MAX_FILE_SIZE:
            logger.warning(f"文件大小超过限制: {file.size} > {settings.MAX_FILE_SIZE}")
            raise HTTPException(
                status_code=400,
                detail="文件大小超过限制"
            )
        
        # 流式读取文件、计算哈希并保存（避免一次性读取大文件到内存）
        file_path = os.path.join(settings.UPLOAD_DIR, file.filename)
        hash_sha256 = hashlib.sha256()
        
        logger.info(f"开始流式读取文件并计算哈希: {file.filename}")
        # 确保上传目录存在
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # 流式读取、计算哈希并保存文件
        async with aiofiles.open(file_path, "wb") as f:
            chunk_size = 8192  # 8KB chunks
            while chunk := await file.read(chunk_size):
                hash_sha256.update(chunk)
                await f.write(chunk)
        
        content_hash = hash_sha256.hexdigest()
        logger.info(f"计算文件内容哈希完成: {content_hash[:16]}...")
        
        # 检查是否已存在相同内容的简历（去重）
        resume_service = ResumeService(db)
        existing_resume = resume_service.get_resume_by_content_hash(content_hash)
        if existing_resume:
            logger.info(f"检测到重复简历 - 已存在的简历ID: {existing_resume.id}, 文件名: {existing_resume.filename}")
            # 删除刚上传的重复文件
            if os.path.exists(file_path):
                os.remove(file_path)
            # 返回已存在的简历，不创建新记录
            return existing_resume
        
        # 创建简历记录（暂时不设置 content_hash，等文件处理完成后设置）
        resume_data = ResumeCreate(
            title=title,
            filename=file.filename,
            file_path=file_path,
            file_size=file.size,
            file_type=file_ext
        )
        logger.info(f"数据库操作 - 创建简历记录")
        logger.info(f"操作数据: {resume_data.model_dump()}")
        
        resume = resume_service.create_resume(resume_data)
        logger.info(f"简历记录创建成功 - ID: {resume.id}")
        
        # 临时保存 content_hash 到数据库（文件处理完成后会更新）
        db_resume = db.query(Resume).filter(Resume.id == resume.id).first()
        if db_resume:
            db_resume.content_hash = content_hash
            db.commit()
            logger.info(f"已保存内容哈希到数据库 - 简历ID: {resume.id}")
        
        # 启动后台异步处理文件内容（使用 BackgroundTasks 确保任务正确执行）
        logger.info(f"启动后台处理文件内容 - 简历ID: {resume.id}, 文件路径: {file_path}")
        file_processor = FileProcessor()
        # 使用 BackgroundTasks 而不是 asyncio.create_task，确保任务在响应返回后执行
        background_tasks.add_task(
            file_processor.process_resume_async,
            resume.id,
            file_path
        )
        logger.info(f"后台处理任务已添加到队列 - 简历ID: {resume.id}")
        
        logger.info("=== 简历上传请求完成 ===")
        return resume
        
    except Exception as e:
        log_error(logger, e, "简历上传")
        # 清理已上传的文件
        if 'file_path' in locals() and os.path.exists(file_path):
            logger.info(f"清理已上传的文件: {file_path}")
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("", response_model=ResumeList)
async def get_resumes(
    page: int = 1,
    size: int = 10,
    db: Session = Depends(get_db)
):
    """获取简历列表"""
    
    resume_service = ResumeService(db)
    resumes, total = resume_service.get_resumes(page=page, size=size)
        
    return ResumeList(
        resumes=resumes,
        total=total,
        page=page,
        size=size
    )

@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """获取单个简历"""
    resume_service = ResumeService(db)
    resume = resume_service.get_resume(resume_id)
    
    if not resume:
        raise HTTPException(status_code=404, detail="简历不存在")
    
    return resume

@router.put("/{resume_id}", response_model=ResumeResponse)
async def update_resume(
    resume_id: int,
    resume_update: ResumeUpdate,
    db: Session = Depends(get_db)
):
    """更新简历信息"""
    resume_service = ResumeService(db)
    resume = resume_service.update_resume(resume_id, resume_update)
    
    if not resume:
        raise HTTPException(status_code=404, detail="简历不存在")
    
    return resume

@router.delete("/{resume_id}")
async def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """删除简历"""
    resume_service = ResumeService(db)
    success = resume_service.delete_resume(resume_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="简历不存在")
    
    return {"message": "简历删除成功"}

@router.post("/{resume_id}/reprocess")
async def reprocess_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """重新处理简历"""
    resume_service = ResumeService(db)
    resume = resume_service.get_resume(resume_id)
    
    if not resume:
        raise HTTPException(status_code=404, detail="简历不存在")
    
    # 重新处理文件
    file_processor = FileProcessor()
    #await file_processor.process_resume_async(resume_id, resume.file_path)
    # 使用asyncio.create_task启动后台任务，不等待完成
    asyncio.create_task(file_processor.process_resume_async(resume.id, resume.file_path))
      
    return {"message": "简历重新处理完成"}