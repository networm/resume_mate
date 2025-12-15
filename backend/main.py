#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Resume Mate Backend - 简历管理应用后端
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
import logging
from pathlib import Path

from app.core.config import settings

# 配置日志
logger = logging.getLogger(__name__)
from app.api import resume, knowledge_base, search, chat, boss
from app.core.database import engine, Base
# 导入所有模型以确保表被创建
from app.models import resume as resume_models, chat as chat_models, boss as boss_models
# 导入任务调度器
from app.tasks.scheduler import scheduler

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 生命周期事件处理器
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动事件
    try:
        scheduler.start()
        logger.info("任务调度器启动成功")
    except Exception as e:
        logger.error(f"启动任务调度器失败: {str(e)}")
    
    logger.info("应用启动完成")
    yield
    
    # 关闭事件
    try:
        scheduler.stop()
        logger.info("任务调度器已停止")
    except Exception as e:
        logger.error(f"停止任务调度器失败: {str(e)}")
    
    logger.info("应用关闭完成")

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="智能简历管理应用后端API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境建议指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 创建上传目录
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

# 静态文件服务
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# 注册路由
app.include_router(resume.router, prefix="/api/resumes", tags=["简历管理"])
app.include_router(knowledge_base.router, prefix="/api/knowledge", tags=["知识库"])
app.include_router(search.router, prefix="/api/search", tags=["搜索"])
app.include_router(chat.router, prefix="/api/chat", tags=["智能问答"])
app.include_router(boss.router, prefix="/api/boss", tags=["BOSS招聘"])

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Resume Mate API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD
    )