#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务调度器
"""

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.tasks.boss_tasks import (
    daily_sync_task,
    daily_report_task,
    auto_reply_task,
    weekly_summary_task,
    cleanup_old_data_task
)

# 配置日志
logger = logging.getLogger(__name__)

class TaskScheduler:
    """任务调度器"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False
        logger.info("TaskScheduler初始化完成")
    
    def start(self):
        """启动调度器"""
        try:
            if self.is_running:
                logger.warning("调度器已在运行")
                return
            
            # 添加定时任务
            self._add_jobs()
            
            # 启动调度器
            self.scheduler.start()
            self.is_running = True
            
            logger.info("任务调度器启动成功")
            
        except Exception as e:
            logger.error(f"启动调度器失败: {str(e)}", exc_info=True)
    
    def stop(self):
        """停止调度器"""
        try:
            if not self.is_running:
                logger.warning("调度器未运行")
                return
            
            self.scheduler.shutdown()
            self.is_running = False
            
            logger.info("任务调度器已停止")
            
        except Exception as e:
            logger.error(f"停止调度器失败: {str(e)}", exc_info=True)
    
    def _add_jobs(self):
        """添加定时任务"""
        try:
            # BOSS定时任务已停止启动（改为前端指令解析模式）
            # 任务代码保留在 boss_tasks.py 中，但不再自动执行
            # 如需执行，可通过API手动触发
            
            # 1. 每日同步任务 - 已停止启动
            # self.scheduler.add_job(
            #     daily_sync_task,
            #     trigger=IntervalTrigger(hours=1),
            #     id='daily_sync',
            #     name='每日同步任务',
            #     replace_existing=True,
            #     max_instances=1
            # )
            
            # 2. 每日报告任务 - 已停止启动（报告功能仍可通过API手动触发）
            # self.scheduler.add_job(
            #     daily_report_task,
            #     trigger=CronTrigger(hour=23, minute=0),
            #     id='daily_report',
            #     name='每日报告任务',
            #     replace_existing=True,
            #     max_instances=1
            # )
            
            # 3. 自动回复任务 - 已停止启动
            # self.scheduler.add_job(
            #     auto_reply_task,
            #     trigger=IntervalTrigger(minutes=30),
            #     id='auto_reply',
            #     name='自动回复任务',
            #     replace_existing=True,
            #     max_instances=1
            # )
            
            # 4. 周总结任务 - 已停止启动（可通过API手动触发）
            # self.scheduler.add_job(
            #     weekly_summary_task,
            #     trigger=CronTrigger(day_of_week=0, hour=9, minute=0),
            #     id='weekly_summary',
            #     name='周总结任务',
            #     replace_existing=True,
            #     max_instances=1
            # )
            
            # 5. 清理旧数据任务 - 已停止启动（可通过API手动触发）
            # self.scheduler.add_job(
            #     cleanup_old_data_task,
            #     trigger=CronTrigger(day=1, hour=2, minute=0),
            #     id='cleanup_old_data',
            #     name='清理旧数据任务',
            #     replace_existing=True,
            #     max_instances=1
            # )
            
            logger.info("定时任务已停止启动")
            
        except Exception as e:
            logger.error(f"添加定时任务失败: {str(e)}", exc_info=True)
    
    def get_jobs(self):
        """获取所有任务"""
        try:
            jobs = self.scheduler.get_jobs()
            return [
                {
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                }
                for job in jobs
            ]
        except Exception as e:
            logger.error(f"获取任务列表失败: {str(e)}", exc_info=True)
            return []
    
    def trigger_job(self, job_id: str):
        """手动触发任务"""
        try:
            self.scheduler.trigger_job(job_id)
            logger.info(f"手动触发任务: {job_id}")
            return True
        except Exception as e:
            logger.error(f"触发任务失败: {str(e)}", exc_info=True)
            return False
    
    def pause_job(self, job_id: str):
        """暂停任务"""
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"暂停任务: {job_id}")
            return True
        except Exception as e:
            logger.error(f"暂停任务失败: {str(e)}", exc_info=True)
            return False
    
    def resume_job(self, job_id: str):
        """恢复任务"""
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"恢复任务: {job_id}")
            return True
        except Exception as e:
            logger.error(f"恢复任务失败: {str(e)}", exc_info=True)
            return False


# 全局调度器实例
scheduler = TaskScheduler()
