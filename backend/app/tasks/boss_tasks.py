#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOSS定时任务

注意：定时任务已停止自动启动（改为前端指令解析模式）
任务代码保留在此文件中，可通过API手动触发
如需恢复自动执行，需要重新设计为前端执行模式
"""

import logging
import asyncio
from datetime import datetime, date
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
# MCP服务已删除，BOSS操作已改为前端指令解析模式
# from app.services.mcp_service import MCPService
# from app.services.boss_service import BOSSService
from app.services.boss_report_service import BOSSReportService

# 配置日志
logger = logging.getLogger(__name__)

class BOSSTaskManager:
    """BOSS任务管理器（已停止自动启动）"""
    
    def __init__(self):
        # MCP和BOSSService已不再使用，BOSS操作改为前端执行
        # self.mcp_service = MCPService()
        # self.boss_service = BOSSService(self.mcp_service)
        self.report_service = BOSSReportService()
        self.is_initialized = False
        logger.info("BOSSTaskManager初始化完成（任务已停止自动启动）")
    
    async def initialize(self):
        """初始化任务管理器（已废弃，MCP服务已删除）"""
        try:
            # MCP服务已删除，不再初始化
            # await self.mcp_service.initialize_mcp()
            self.is_initialized = True
            logger.info("BOSSTaskManager初始化成功（仅报告服务可用）")
        except Exception as e:
            logger.error(f"BOSSTaskManager初始化失败: {str(e)}", exc_info=True)
    
    async def daily_sync_task(self):
        """每日同步任务 - 已停止自动启动（BOSS操作已改为前端指令解析模式）"""
        try:
            logger.warning("每日同步任务已停止自动启动，BOSS操作已改为前端指令解析模式")
            logger.info("如需执行同步，请通过前端指令解析功能手动触发")
            # 原任务代码已注释，因为依赖MCP服务
            # if not self.is_initialized:
            #     await self.initialize()
            # 
            # db = SessionLocal()
            # try:
            #     # 1. 获取新简历（这里可以设置搜索关键词）
            #     search_keywords = ["Python工程师", "前端开发", "后端开发", "Java工程师"]
            #     ...
            # finally:
            #     db.close()
                
        except Exception as e:
            logger.error(f"每日同步任务失败: {str(e)}", exc_info=True)
    
    async def daily_report_task(self):
        """每日报告任务 - 已停止自动启动（可通过API手动触发）"""
        try:
            logger.info("开始执行每日报告任务（手动触发）")
            
            db = SessionLocal()
            try:
                # 生成昨日报告
                yesterday = (date.today() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
                
                report = await self.report_service.generate_daily_report(yesterday, db)
                
                if report:
                    logger.info(f"每日报告生成成功: {yesterday}")
                else:
                    logger.warning(f"每日报告生成失败: {yesterday}")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"每日报告任务失败: {str(e)}", exc_info=True)
    
    async def auto_reply_task(self):
        """自动回复任务 - 已停止自动启动（BOSS操作已改为前端指令解析模式）"""
        try:
            logger.warning("自动回复任务已停止自动启动，BOSS操作已改为前端指令解析模式")
            logger.info("如需执行自动回复，请通过前端指令解析功能手动触发")
            # 原任务代码已注释，因为依赖MCP和BOSSService
            # if not self.is_initialized:
            #     await self.initialize()
            # 
            # db = SessionLocal()
            # try:
            #     messages = await self.boss_service.get_unread_messages()
            #     ...
            # finally:
            #     db.close()
                
        except Exception as e:
            logger.error(f"自动回复任务失败: {str(e)}", exc_info=True)
    
    async def weekly_summary_task(self):
        """周总结任务 - 已停止自动启动（可通过API手动触发）"""
        try:
            logger.info("开始执行周总结任务（手动触发）")
            
            db = SessionLocal()
            try:
                # 计算上周的日期范围
                today = date.today()
                days_since_monday = today.weekday()
                last_monday = today - datetime.timedelta(days=days_since_monday + 7)
                
                # 生成周总结
                weekly_summary = await self.report_service.generate_weekly_summary(
                    last_monday.strftime("%Y-%m-%d"), db
                )
                
                if weekly_summary and "error" not in weekly_summary:
                    logger.info(f"周总结生成成功: {last_monday}")
                else:
                    logger.warning(f"周总结生成失败: {last_monday}")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"周总结任务失败: {str(e)}", exc_info=True)
    
    async def cleanup_old_data_task(self):
        """清理旧数据任务 - 每月执行一次"""
        try:
            logger.info("开始执行清理旧数据任务")
            
            db = SessionLocal()
            try:
                # 清理30天前的互动记录
                from app.models.boss import BOSSInteraction
                from datetime import timedelta
                
                cutoff_date = datetime.now() - timedelta(days=30)
                
                old_interactions = db.query(BOSSInteraction).filter(
                    BOSSInteraction.created_at < cutoff_date
                ).all()
                
                for interaction in old_interactions:
                    db.delete(interaction)
                
                db.commit()
                
                logger.info(f"清理了 {len(old_interactions)} 条旧互动记录")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"清理旧数据任务失败: {str(e)}", exc_info=True)
    
    async def close(self):
        """关闭任务管理器"""
        try:
            # MCP服务已删除，不再需要关闭
            # await self.mcp_service.close()
            logger.info("BOSSTaskManager已关闭")
        except Exception as e:
            logger.error(f"关闭BOSSTaskManager失败: {str(e)}", exc_info=True)


# 全局任务管理器实例
task_manager = BOSSTaskManager()

# 任务函数（供调度器调用）
async def daily_sync_task():
    """每日同步任务"""
    await task_manager.daily_sync_task()

async def daily_report_task():
    """每日报告任务"""
    await task_manager.daily_report_task()

async def auto_reply_task():
    """自动回复任务"""
    await task_manager.auto_reply_task()

async def weekly_summary_task():
    """周总结任务"""
    await task_manager.weekly_summary_task()

async def cleanup_old_data_task():
    """清理旧数据任务"""
    await task_manager.cleanup_old_data_task()
