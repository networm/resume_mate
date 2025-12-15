#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOSS报告服务 - 生成每日招聘报告
"""

import logging
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, date, timedelta

from app.models.boss import BOSSResume, BOSSInteraction, BOSSDailyReport
from app.models.schemas import BOSSDailyReportResponse
from app.services.langchain_manager import langchain_manager

# 配置日志
logger = logging.getLogger(__name__)

class BOSSReportService:
    """BOSS报告服务"""
    
    def __init__(self):
        logger.info("BOSSReportService初始化完成")
    
    async def generate_daily_report(self, report_date: str, db: Session) -> Optional[BOSSDailyReportResponse]:
        """生成每日报告"""
        try:
            logger.info(f"生成每日报告: {report_date}")
            
            # 解析日期
            try:
                target_date = datetime.strptime(report_date, "%Y-%m-%d").date()
            except ValueError:
                logger.error(f"无效的日期格式: {report_date}")
                return None
            
            # 检查是否已存在报告
            existing_report = db.query(BOSSDailyReport).filter(
                BOSSDailyReport.report_date == target_date
            ).first()
            
            if existing_report:
                logger.info(f"报告已存在: {report_date}")
                return BOSSDailyReportResponse(
                    id=existing_report.id,
                    report_date=existing_report.report_date.strftime("%Y-%m-%d"),
                    total_resumes=existing_report.total_resumes,
                    total_interactions=existing_report.total_interactions,
                    total_messages=existing_report.total_messages,
                    total_replies=existing_report.total_replies,
                    summary=existing_report.summary,
                    insights=existing_report.insights,
                    recommendations=existing_report.recommendations,
                    report_content=existing_report.report_content,
                    created_at=existing_report.created_at
                )
            
            # 统计当日数据
            stats = await self._collect_daily_stats(target_date, db)
            
            # 生成AI总结和洞察
            ai_content = await self._generate_ai_content(stats, target_date)
            
            # 创建报告
            report = BOSSDailyReport(
                report_date=target_date,
                total_resumes=stats["total_resumes"],
                total_interactions=stats["total_interactions"],
                total_messages=stats["total_messages"],
                total_replies=stats["total_replies"],
                summary=ai_content["summary"],
                insights=ai_content["insights"],
                recommendations=ai_content["recommendations"],
                report_content={
                    "stats": stats,
                    "ai_content": ai_content,
                    "generated_at": datetime.now().isoformat()
                }
            )
            
            db.add(report)
            db.commit()
            db.refresh(report)
            
            logger.info(f"每日报告生成成功: {report.id}")
            return BOSSDailyReportResponse(
                id=report.id,
                report_date=report.report_date.strftime("%Y-%m-%d"),
                total_resumes=report.total_resumes,
                total_interactions=report.total_interactions,
                total_messages=report.total_messages,
                total_replies=report.total_replies,
                summary=report.summary,
                insights=report.insights,
                recommendations=report.recommendations,
                report_content=report.report_content,
                created_at=report.created_at
            )
            
        except Exception as e:
            logger.error(f"生成每日报告失败: {str(e)}", exc_info=True)
            db.rollback()
            return None
    
    async def _collect_daily_stats(self, target_date: date, db: Session) -> Dict[str, Any]:
        """收集当日统计数据"""
        try:
            # 计算日期范围
            start_datetime = datetime.combine(target_date, datetime.min.time())
            end_datetime = datetime.combine(target_date, datetime.max.time())
            
            # 统计新增简历数
            total_resumes = db.query(BOSSResume).filter(
                and_(
                    BOSSResume.created_at >= start_datetime,
                    BOSSResume.created_at <= end_datetime
                )
            ).count()
            
            # 统计互动总数
            total_interactions = db.query(BOSSInteraction).filter(
                and_(
                    BOSSInteraction.created_at >= start_datetime,
                    BOSSInteraction.created_at <= end_datetime
                )
            ).count()
            
            # 统计消息数
            total_messages = db.query(BOSSInteraction).filter(
                and_(
                    BOSSInteraction.created_at >= start_datetime,
                    BOSSInteraction.created_at <= end_datetime,
                    BOSSInteraction.interaction_type == "message"
                )
            ).count()
            
            # 统计回复数
            total_replies = db.query(BOSSInteraction).filter(
                and_(
                    BOSSInteraction.created_at >= start_datetime,
                    BOSSInteraction.created_at <= end_datetime,
                    BOSSInteraction.interaction_type == "reply"
                )
            ).count()
            
            # 获取热门职位
            popular_positions = db.query(
                BOSSResume.position,
                func.count(BOSSResume.id).label('count')
            ).filter(
                and_(
                    BOSSResume.created_at >= start_datetime,
                    BOSSResume.created_at <= end_datetime,
                    BOSSResume.position.isnot(None)
                )
            ).group_by(BOSSResume.position).order_by(
                func.count(BOSSResume.id).desc()
            ).limit(5).all()
            
            # 获取互动成功率
            successful_interactions = db.query(BOSSInteraction).filter(
                and_(
                    BOSSInteraction.created_at >= start_datetime,
                    BOSSInteraction.created_at <= end_datetime,
                    BOSSInteraction.status == "success"
                )
            ).count()
            
            success_rate = (successful_interactions / total_interactions * 100) if total_interactions > 0 else 0
            
            # 获取候选人来源分析
            candidate_sources = db.query(
                func.date(BOSSResume.created_at).label('date'),
                func.count(BOSSResume.id).label('count')
            ).filter(
                and_(
                    BOSSResume.created_at >= start_datetime,
                    BOSSResume.created_at <= end_datetime
                )
            ).group_by(func.date(BOSSResume.created_at)).all()
            
            stats = {
                "total_resumes": total_resumes,
                "total_interactions": total_interactions,
                "total_messages": total_messages,
                "total_replies": total_replies,
                "success_rate": round(success_rate, 2),
                "popular_positions": [{"position": pos, "count": count} for pos, count in popular_positions],
                "candidate_sources": [{"date": str(d), "count": count} for d, count in candidate_sources],
                "date": target_date.strftime("%Y-%m-%d")
            }
            
            logger.info(f"统计数据收集完成: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"收集统计数据失败: {str(e)}", exc_info=True)
            return {
                "total_resumes": 0,
                "total_interactions": 0,
                "total_messages": 0,
                "total_replies": 0,
                "success_rate": 0,
                "popular_positions": [],
                "candidate_sources": [],
                "date": target_date.strftime("%Y-%m-%d")
            }
    
    async def _generate_ai_content(self, stats: Dict[str, Any], target_date: date) -> Dict[str, str]:
        """使用AI生成报告内容"""
        try:
            # 构建统计信息文本
            stats_text = f"""
日期: {target_date.strftime("%Y年%m月%d日")}
新增简历: {stats['total_resumes']} 份
总互动数: {stats['total_interactions']} 次
发送消息: {stats['total_messages']} 条
回复消息: {stats['total_replies']} 条
互动成功率: {stats['success_rate']}%

热门职位:
"""
            
            for pos_info in stats['popular_positions']:
                stats_text += f"- {pos_info['position']}: {pos_info['count']} 份\n"
            
            # 生成总结
            summary_prompt = f"""
基于以下BOSS直聘招聘数据，生成一份简洁的每日总结报告：

{stats_text}

请生成：
1. 当日招聘活动总结（2-3句话）
2. 关键数据亮点
3. 主要成就或问题

要求：简洁明了，突出关键信息，字数控制在150字以内。
"""
            
            summary = langchain_manager.answer_with_context("", summary_prompt)
            
            # 生成洞察
            insights_prompt = f"""
基于以下BOSS直聘招聘数据，分析招聘趋势和洞察：

{stats_text}

请分析：
1. 招聘效率分析
2. 候选人质量趋势
3. 互动效果评估
4. 潜在问题识别

要求：提供有价值的洞察，字数控制在200字以内。
"""
            
            insights = langchain_manager.answer_with_context("", insights_prompt)
            
            # 生成建议
            recommendations_prompt = f"""
基于以下BOSS直聘招聘数据和洞察，提供改进建议：

{stats_text}

洞察：{insights}

请提供：
1. 短期改进建议（1-2条）
2. 长期优化策略（1-2条）
3. 重点关注事项

要求：具体可操作，字数控制在150字以内。
"""
            
            recommendations = langchain_manager.answer_with_context("", recommendations_prompt)
            
            ai_content = {
                "summary": summary,
                "insights": insights,
                "recommendations": recommendations
            }
            
            logger.info("AI内容生成成功")
            return ai_content
            
        except Exception as e:
            logger.error(f"生成AI内容失败: {str(e)}", exc_info=True)
            return {
                "summary": f"{target_date.strftime('%Y年%m月%d日')}招聘活动正常进行，共处理{stats['total_resumes']}份简历，完成{stats['total_interactions']}次互动。",
                "insights": "数据收集正常，建议继续关注候选人质量和互动效果。",
                "recommendations": "建议优化搜索策略，提高候选人匹配度，加强后续跟进。"
            }
    
    async def get_report_by_date(self, report_date: str, db: Session) -> Optional[BOSSDailyReportResponse]:
        """获取指定日期的报告"""
        try:
            target_date = datetime.strptime(report_date, "%Y-%m-%d").date()
            
            report = db.query(BOSSDailyReport).filter(
                BOSSDailyReport.report_date == target_date
            ).first()
            
            if not report:
                return None
            
            return BOSSDailyReportResponse(
                id=report.id,
                report_date=report.report_date.strftime("%Y-%m-%d"),
                total_resumes=report.total_resumes,
                total_interactions=report.total_interactions,
                total_messages=report.total_messages,
                total_replies=report.total_replies,
                summary=report.summary,
                insights=report.insights,
                recommendations=report.recommendations,
                report_content=report.report_content,
                created_at=report.created_at
            )
            
        except Exception as e:
            logger.error(f"获取报告失败: {str(e)}", exc_info=True)
            return None
    
    async def get_reports_range(self, start_date: str, end_date: str, db: Session) -> List[BOSSDailyReportResponse]:
        """获取日期范围内的报告"""
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
            
            reports = db.query(BOSSDailyReport).filter(
                and_(
                    BOSSDailyReport.report_date >= start,
                    BOSSDailyReport.report_date <= end
                )
            ).order_by(BOSSDailyReport.report_date.desc()).all()
            
            return [
                BOSSDailyReportResponse(
                    id=report.id,
                    report_date=report.report_date.strftime("%Y-%m-%d"),
                    total_resumes=report.total_resumes,
                    total_interactions=report.total_interactions,
                    total_messages=report.total_messages,
                    total_replies=report.total_replies,
                    summary=report.summary,
                    insights=report.insights,
                    recommendations=report.recommendations,
                    report_content=report.report_content,
                    created_at=report.created_at
                )
                for report in reports
            ]
            
        except Exception as e:
            logger.error(f"获取报告范围失败: {str(e)}", exc_info=True)
            return []
    
    async def generate_weekly_summary(self, week_start_date: str, db: Session) -> Dict[str, Any]:
        """生成周总结报告"""
        try:
            start_date = datetime.strptime(week_start_date, "%Y-%m-%d").date()
            end_date = start_date + timedelta(days=6)
            
            # 获取一周内的所有报告
            reports = await self.get_reports_range(
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d"),
                db
            )
            
            if not reports:
                return {"error": "该周没有报告数据"}
            
            # 汇总数据
            total_resumes = sum(r.total_resumes for r in reports)
            total_interactions = sum(r.total_interactions for r in reports)
            total_messages = sum(r.total_messages for r in reports)
            total_replies = sum(r.total_replies for r in reports)
            
            avg_success_rate = sum(
                (r.total_replies / r.total_messages * 100) if r.total_messages > 0 else 0
                for r in reports
            ) / len(reports)
            
            weekly_summary = {
                "week_start": week_start_date,
                "week_end": end_date.strftime("%Y-%m-%d"),
                "total_resumes": total_resumes,
                "total_interactions": total_interactions,
                "total_messages": total_messages,
                "total_replies": total_replies,
                "avg_success_rate": round(avg_success_rate, 2),
                "daily_reports": len(reports),
                "trend": "上升" if len(reports) > 1 and reports[0].total_resumes > reports[-1].total_resumes else "稳定"
            }
            
            logger.info(f"周总结生成成功: {weekly_summary}")
            return weekly_summary
            
        except Exception as e:
            logger.error(f"生成周总结失败: {str(e)}", exc_info=True)
            return {"error": str(e)}
