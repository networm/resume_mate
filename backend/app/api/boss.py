#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOSS招聘API
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
import logging

from app.core.database import get_db
# MCP服务已不再使用，改为前端指令解析模式
# from app.services.mcp_service import MCPService
# from app.services.boss_service import BOSSService
from app.services.boss_report_service import BOSSReportService
from app.tasks.scheduler import scheduler
from app.models.schemas import (
    BOSSSearchRequest, BOSSSearchResponse, BOSSResumeResponse,
    BOSSInteractionResponse, BOSSDailyReportResponse
)

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()

# 全局服务实例（仅保留报告服务，BOSS操作已改为前端执行）
# mcp_service = MCPService()
# boss_service = BOSSService(mcp_service)
report_service = BOSSReportService()

# BOSS操作已改为前端指令解析模式，以下路由已废弃
# @router.post("/search", response_model=BOSSSearchResponse)
# async def search_candidates(...):
#     """搜索BOSS候选人 - 已废弃，请使用前端指令解析"""

@router.get("/resumes", response_model=List[BOSSResumeResponse])
async def get_boss_resumes(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """获取BOSS简历列表"""
    try:
        from app.models.boss import BOSSResume
        
        resumes = db.query(BOSSResume).offset(offset).limit(limit).all()
        
        return [
            BOSSResumeResponse(
                id=resume.id,
                boss_resume_id=resume.boss_resume_id,
                candidate_name=resume.candidate_name,
                position=resume.position,
                boss_url=resume.boss_url,
                raw_data=resume.raw_data,
                resume_id=resume.resume_id,
                sync_status=resume.sync_status,
                created_at=resume.created_at,
                updated_at=resume.updated_at
            )
            for resume in resumes
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/resumes/{resume_id}", response_model=BOSSResumeResponse)
async def get_boss_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """获取BOSS简历详情"""
    try:
        from app.models.boss import BOSSResume
        
        resume = db.query(BOSSResume).filter(BOSSResume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")
        
        return BOSSResumeResponse(
            id=resume.id,
            boss_resume_id=resume.boss_resume_id,
            candidate_name=resume.candidate_name,
            position=resume.position,
            boss_url=resume.boss_url,
            raw_data=resume.raw_data,
            resume_id=resume.resume_id,
            sync_status=resume.sync_status,
            created_at=resume.created_at,
            updated_at=resume.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# BOSS操作已改为前端指令解析模式，以下路由已废弃
# @router.post("/resumes/{resume_id}/sync")
# async def sync_boss_resume(...):
#     """同步BOSS简历到系统 - 已废弃，请使用前端指令解析"""

# BOSS操作已改为前端指令解析模式，以下路由已废弃
# @router.get("/messages")
# async def get_boss_messages(...):
#     """获取BOSS消息列表 - 已废弃，请使用前端指令解析"""

# BOSS操作已改为前端指令解析模式，以下路由已废弃
# @router.post("/messages/{resume_id}/reply")
# async def reply_boss_message(...):
#     """回复BOSS消息 - 已废弃，请使用前端指令解析"""

@router.get("/interactions", response_model=List[BOSSInteractionResponse])
async def get_boss_interactions(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """获取操作历史"""
    try:
        from app.models.boss import BOSSInteraction
        
        interactions = db.query(BOSSInteraction).order_by(
            BOSSInteraction.created_at.desc()
        ).offset(offset).limit(limit).all()
        
        return [
            BOSSInteractionResponse(
                id=interaction.id,
                boss_resume_id=interaction.boss_resume_id,
                interaction_type=interaction.interaction_type,
                content=interaction.content,
                ai_decision=interaction.ai_decision,
                executed_at=interaction.executed_at,
                result=interaction.result,
                status=interaction.status,
                created_at=interaction.created_at
            )
            for interaction in interactions
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reports/daily/{report_date}", response_model=BOSSDailyReportResponse)
async def get_daily_report(
    report_date: str,
    db: Session = Depends(get_db)
):
    """获取每日报告"""
    try:
        report = await report_service.get_report_by_date(report_date, db)
        if not report:
            raise HTTPException(status_code=404, detail="报告不存在")
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reports/generate")
async def generate_daily_report(
    report_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """手动触发报告生成"""
    try:
        if not report_date:
            report_date = datetime.now().strftime("%Y-%m-%d")
        
        report = await report_service.generate_daily_report(report_date, db)
        if not report:
            raise HTTPException(status_code=500, detail="报告生成失败")
        
        return {
            "message": "报告生成成功",
            "report": report
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reports/range")
async def get_reports_range(
    start_date: str,
    end_date: str,
    db: Session = Depends(get_db)
):
    """获取日期范围内的报告"""
    try:
        reports = await report_service.get_reports_range(start_date, end_date, db)
        
        return {
            "reports": reports,
            "total": len(reports),
            "start_date": start_date,
            "end_date": end_date
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reports/weekly/{week_start_date}")
async def get_weekly_summary(
    week_start_date: str,
    db: Session = Depends(get_db)
):
    """获取周总结报告"""
    try:
        summary = await report_service.generate_weekly_summary(week_start_date, db)
        
        return {
            "weekly_summary": summary
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_boss_stats(
    db: Session = Depends(get_db)
):
    """获取BOSS统计信息"""
    try:
        from app.models.boss import BOSSResume, BOSSInteraction, BOSSDailyReport
        
        # 总简历数
        total_resumes = db.query(BOSSResume).count()
        
        # 总互动数
        total_interactions = db.query(BOSSInteraction).count()
        
        # 今日新增
        from sqlalchemy import func
        today = date.today()
        today_resumes = db.query(BOSSResume).filter(
            func.date(BOSSResume.created_at) == today
        ).count()
        
        today_interactions = db.query(BOSSInteraction).filter(
            func.date(BOSSInteraction.created_at) == today
        ).count()
        
        # 同步状态统计
        synced_resumes = db.query(BOSSResume).filter(
            BOSSResume.sync_status == "synced"
        ).count()
        
        pending_resumes = db.query(BOSSResume).filter(
            BOSSResume.sync_status == "pending"
        ).count()
        
        return {
            "total_resumes": total_resumes,
            "total_interactions": total_interactions,
            "today_resumes": today_resumes,
            "today_interactions": today_interactions,
            "synced_resumes": synced_resumes,
            "pending_resumes": pending_resumes,
            "sync_rate": (synced_resumes / total_resumes * 100) if total_resumes > 0 else 0
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# BOSS操作已改为前端指令解析模式，以下路由已废弃
# @router.post("/auto-reply")
# async def trigger_auto_reply(...):
#     """触发自动回复任务 - 已废弃，请使用前端指令解析"""

@router.get("/tasks")
async def get_scheduled_tasks():
    """获取定时任务列表"""
    try:
        jobs = scheduler.get_jobs()
        return {
            "tasks": jobs,
            "total": len(jobs)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/{job_id}/trigger")
async def trigger_task(job_id: str):
    """手动触发任务"""
    try:
        success = scheduler.trigger_job(job_id)
        if success:
            return {"message": f"任务 {job_id} 触发成功"}
        else:
            raise HTTPException(status_code=500, detail=f"触发任务 {job_id} 失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/{job_id}/pause")
async def pause_task(job_id: str):
    """暂停任务"""
    try:
        success = scheduler.pause_job(job_id)
        if success:
            return {"message": f"任务 {job_id} 已暂停"}
        else:
            raise HTTPException(status_code=500, detail=f"暂停任务 {job_id} 失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/{job_id}/resume")
async def resume_task(job_id: str):
    """恢复任务"""
    try:
        success = scheduler.resume_job(job_id)
        if success:
            return {"message": f"任务 {job_id} 已恢复"}
        else:
            raise HTTPException(status_code=500, detail=f"恢复任务 {job_id} 失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# MCP服务已删除，以下路由已废弃
# @router.get("/mcp/stats")
# async def get_mcp_stats():
#     """获取MCP服务状态 - 已废弃，MCP服务已删除"""
