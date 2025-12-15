#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOSS招聘服务 - 封装BOSS网站操作逻辑
"""

import uuid
import logging
import asyncio
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from app.services.mcp_service import MCPService
from app.models.boss import BOSSResume, BOSSInteraction
from app.models.resume import Resume
from app.models.schemas import BOSSResumeResponse, BOSSInteractionResponse
from app.services.langchain_manager import langchain_manager

# 配置日志
logger = logging.getLogger(__name__)

class BOSSService:
    """BOSS招聘服务"""
    
    def __init__(self, mcp_service: MCPService):
        self.mcp_service = mcp_service
        self.boss_base_url = "https://www.zhipin.com"
        logger.info("BOSSService初始化完成")
    
    async def search_candidates(self, keywords: str, filters: Optional[Dict] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """在BOSS搜索候选人"""
        try:
            logger.info(f"开始搜索BOSS候选人: {keywords}")
            
            # 记录搜索操作
            search_params = {
                "keywords": keywords,
                "filters": filters or {},
                "limit": limit
            }
            
            # 1. 导航到BOSS搜索页面
            await self.mcp_service.execute_boss_operation("navigate", {
                "url": f"{self.boss_base_url}/web/geek/job"
            })
            
            # 2. 等待页面加载
            await self.mcp_service.execute_boss_operation("wait", {
                "timeout": 3000
            })
            
            # 3. 输入搜索关键词
            await self.mcp_service.execute_boss_operation("input", {
                "selector": "input[name='query']",
                "text": keywords
            })
            
            # 4. 点击搜索按钮
            await self.mcp_service.execute_boss_operation("click", {
                "selector": "button[type='submit']"
            })
            
            # 5. 等待搜索结果加载
            await self.mcp_service.execute_boss_operation("wait", {
                "selector": ".job-list",
                "timeout": 5000
            })
            
            # 6. 获取搜索结果
            result = await self.mcp_service.execute_boss_operation("evaluate", {
                "script": """
                const jobCards = document.querySelectorAll('.job-card-wrapper');
                const results = [];
                for (let i = 0; i < Math.min(jobCards.length, 20); i++) {
                    const card = jobCards[i];
                    const title = card.querySelector('.job-title')?.textContent?.trim();
                    const company = card.querySelector('.company-name')?.textContent?.trim();
                    const salary = card.querySelector('.salary')?.textContent?.trim();
                    const location = card.querySelector('.job-area')?.textContent?.trim();
                    const link = card.querySelector('a')?.href;
                    
                    if (title && company) {
                        results.push({
                            title: title,
                            company: company,
                            salary: salary || '',
                            location: location || '',
                            link: link || '',
                            boss_resume_id: link ? link.split('/')[-1] : ''
                        });
                    }
                }
                return results;
                """
            })
            
            if result.get("success"):
                candidates = result.get("result", [])
                logger.info(f"搜索完成，找到 {len(candidates)} 个候选人")
                return candidates
            else:
                logger.error(f"搜索失败: {result.get('error')}")
                return []
                
        except Exception as e:
            logger.error(f"搜索BOSS候选人失败: {str(e)}", exc_info=True)
            return []
    
    async def get_resume_detail(self, resume_url: str) -> Optional[Dict[str, Any]]:
        """获取简历详情"""
        try:
            logger.info(f"获取简历详情: {resume_url}")
            
            # 1. 导航到简历页面
            await self.mcp_service.execute_boss_operation("navigate", {
                "url": resume_url
            })
            
            # 2. 等待页面加载
            await self.mcp_service.execute_boss_operation("wait", {
                "timeout": 3000
            })
            
            # 3. 获取简历详细信息
            result = await self.mcp_service.execute_boss_operation("evaluate", {
                "script": """
                const resumeData = {
                    name: document.querySelector('.name')?.textContent?.trim() || '',
                    position: document.querySelector('.position')?.textContent?.trim() || '',
                    experience: document.querySelector('.experience')?.textContent?.trim() || '',
                    education: document.querySelector('.education')?.textContent?.trim() || '',
                    skills: Array.from(document.querySelectorAll('.skill-tag')).map(tag => tag.textContent?.trim()).filter(Boolean),
                    workExperience: Array.from(document.querySelectorAll('.work-experience')).map(exp => ({
                        company: exp.querySelector('.company')?.textContent?.trim() || '',
                        position: exp.querySelector('.position')?.textContent?.trim() || '',
                        duration: exp.querySelector('.duration')?.textContent?.trim() || '',
                        description: exp.querySelector('.description')?.textContent?.trim() || ''
                    })),
                    projects: Array.from(document.querySelectorAll('.project')).map(proj => ({
                        name: proj.querySelector('.project-name')?.textContent?.trim() || '',
                        description: proj.querySelector('.project-desc')?.textContent?.trim() || '',
                        duration: proj.querySelector('.project-duration')?.textContent?.trim() || ''
                    }))
                };
                return resumeData;
                """
            })
            
            if result.get("success"):
                resume_data = result.get("result", {})
                resume_data["url"] = resume_url
                resume_data["boss_resume_id"] = resume_url.split('/')[-1]
                logger.info("简历详情获取成功")
                return resume_data
            else:
                logger.error(f"获取简历详情失败: {result.get('error')}")
                return None
                
        except Exception as e:
            logger.error(f"获取简历详情失败: {str(e)}", exc_info=True)
            return None
    
    async def send_message(self, resume_id: str, message: str) -> bool:
        """向候选人发送消息"""
        try:
            logger.info(f"向候选人 {resume_id} 发送消息")
            
            # 1. 导航到简历页面
            resume_url = f"{self.boss_base_url}/geek/job/detail/{resume_id}"
            await self.mcp_service.execute_boss_operation("navigate", {
                "url": resume_url
            })
            
            # 2. 等待页面加载
            await self.mcp_service.execute_boss_operation("wait", {
                "timeout": 3000
            })
            
            # 3. 点击"立即沟通"按钮
            await self.mcp_service.execute_boss_operation("click", {
                "selector": ".btn-startchat"
            })
            
            # 4. 等待聊天窗口打开
            await self.mcp_service.execute_boss_operation("wait", {
                "selector": ".chat-input",
                "timeout": 3000
            })
            
            # 5. 输入消息
            await self.mcp_service.execute_boss_operation("input", {
                "selector": ".chat-input textarea",
                "text": message
            })
            
            # 6. 发送消息
            await self.mcp_service.execute_boss_operation("click", {
                "selector": ".btn-send"
            })
            
            logger.info("消息发送成功")
            return True
            
        except Exception as e:
            logger.error(f"发送消息失败: {str(e)}", exc_info=True)
            return False
    
    async def reply_message(self, resume_id: str, reply: str) -> bool:
        """回复候选人消息"""
        try:
            logger.info(f"回复候选人 {resume_id} 的消息")
            
            # 1. 导航到聊天页面
            chat_url = f"{self.boss_base_url}/geek/chat/{resume_id}"
            await self.mcp_service.execute_boss_operation("navigate", {
                "url": chat_url
            })
            
            # 2. 等待页面加载
            await self.mcp_service.execute_boss_operation("wait", {
                "timeout": 3000
            })
            
            # 3. 输入回复内容
            await self.mcp_service.execute_boss_operation("input", {
                "selector": ".chat-input textarea",
                "text": reply
            })
            
            # 4. 发送回复
            await self.mcp_service.execute_boss_operation("click", {
                "selector": ".btn-send"
            })
            
            logger.info("回复发送成功")
            return True
            
        except Exception as e:
            logger.error(f"回复消息失败: {str(e)}", exc_info=True)
            return False
    
    async def get_unread_messages(self) -> List[Dict[str, Any]]:
        """获取未读消息列表"""
        try:
            logger.info("获取未读消息列表")
            
            # 1. 导航到消息页面
            await self.mcp_service.execute_boss_operation("navigate", {
                "url": f"{self.boss_base_url}/geek/chat"
            })
            
            # 2. 等待页面加载
            await self.mcp_service.execute_boss_operation("wait", {
                "timeout": 3000
            })
            
            # 3. 获取未读消息
            result = await self.mcp_service.execute_boss_operation("evaluate", {
                "script": """
                const messageItems = document.querySelectorAll('.chat-item');
                const unreadMessages = [];
                
                for (let item of messageItems) {
                    const hasUnread = item.querySelector('.unread-badge');
                    if (hasUnread) {
                        const name = item.querySelector('.name')?.textContent?.trim() || '';
                        const lastMessage = item.querySelector('.last-message')?.textContent?.trim() || '';
                        const time = item.querySelector('.time')?.textContent?.trim() || '';
                        const link = item.querySelector('a')?.href || '';
                        const resumeId = link ? link.split('/').pop() : '';
                        
                        unreadMessages.push({
                            name: name,
                            lastMessage: lastMessage,
                            time: time,
                            resumeId: resumeId,
                            link: link
                        });
                    }
                }
                
                return unreadMessages;
                """
            })
            
            if result.get("success"):
                messages = result.get("result", [])
                logger.info(f"获取到 {len(messages)} 条未读消息")
                return messages
            else:
                logger.error(f"获取未读消息失败: {result.get('error')}")
                return []
                
        except Exception as e:
            logger.error(f"获取未读消息失败: {str(e)}", exc_info=True)
            return []
    
    async def sync_resume_to_db(self, boss_resume_data: Dict[str, Any], db: Session) -> Optional[BOSSResumeResponse]:
        """将BOSS简历同步到系统数据库"""
        try:
            logger.info(f"同步BOSS简历到数据库: {boss_resume_data.get('name', 'Unknown')}")
            
            boss_resume_id = boss_resume_data.get("boss_resume_id")
            if not boss_resume_id:
                logger.error("BOSS简历ID缺失")
                return None
            
            # 检查是否已存在
            existing = db.query(BOSSResume).filter(
                BOSSResume.boss_resume_id == boss_resume_id
            ).first()
            
            if existing:
                logger.info(f"BOSS简历已存在: {boss_resume_id}")
                return BOSSResumeResponse(
                    id=existing.id,
                    boss_resume_id=existing.boss_resume_id,
                    candidate_name=existing.candidate_name,
                    position=existing.position,
                    boss_url=existing.boss_url,
                    raw_data=existing.raw_data,
                    resume_id=existing.resume_id,
                    sync_status=existing.sync_status,
                    created_at=existing.created_at,
                    updated_at=existing.updated_at
                )
            
            # 创建新的BOSS简历记录
            boss_resume = BOSSResume(
                boss_resume_id=boss_resume_id,
                candidate_name=boss_resume_data.get("name", ""),
                position=boss_resume_data.get("position", ""),
                boss_url=boss_resume_data.get("url", ""),
                raw_data=boss_resume_data,
                sync_status="pending"
            )
            
            db.add(boss_resume)
            db.commit()
            db.refresh(boss_resume)
            
            # 尝试创建对应的系统简历记录
            try:
                system_resume = await self._create_system_resume(boss_resume_data, db)
                if system_resume:
                    boss_resume.resume_id = system_resume.id
                    boss_resume.sync_status = "synced"
                    db.commit()
            except Exception as e:
                logger.warning(f"创建系统简历失败: {str(e)}")
            
            logger.info(f"BOSS简历同步成功: {boss_resume.id}")
            return BOSSResumeResponse(
                id=boss_resume.id,
                boss_resume_id=boss_resume.boss_resume_id,
                candidate_name=boss_resume.candidate_name,
                position=boss_resume.position,
                boss_url=boss_resume.boss_url,
                raw_data=boss_resume.raw_data,
                resume_id=boss_resume.resume_id,
                sync_status=boss_resume.sync_status,
                created_at=boss_resume.created_at,
                updated_at=boss_resume.updated_at
            )
            
        except Exception as e:
            logger.error(f"同步BOSS简历失败: {str(e)}", exc_info=True)
            db.rollback()
            return None
    
    async def _create_system_resume(self, boss_resume_data: Dict[str, Any], db: Session) -> Optional[Resume]:
        """从BOSS简历数据创建系统简历记录"""
        try:
            # 构建简历内容
            content_parts = []
            
            if boss_resume_data.get("name"):
                content_parts.append(f"姓名: {boss_resume_data['name']}")
            
            if boss_resume_data.get("position"):
                content_parts.append(f"应聘职位: {boss_resume_data['position']}")
            
            if boss_resume_data.get("experience"):
                content_parts.append(f"工作经验: {boss_resume_data['experience']}")
            
            if boss_resume_data.get("education"):
                content_parts.append(f"教育背景: {boss_resume_data['education']}")
            
            if boss_resume_data.get("skills"):
                skills_text = ", ".join(boss_resume_data["skills"])
                content_parts.append(f"技能: {skills_text}")
            
            if boss_resume_data.get("workExperience"):
                content_parts.append("工作经历:")
                for exp in boss_resume_data["workExperience"]:
                    exp_text = f"- {exp.get('company', '')} {exp.get('position', '')} ({exp.get('duration', '')})"
                    content_parts.append(exp_text)
                    if exp.get("description"):
                        content_parts.append(f"  {exp['description']}")
            
            content = "\n".join(content_parts)
            
            # 创建系统简历
            system_resume = Resume(
                title=f"{boss_resume_data.get('name', 'Unknown')} - {boss_resume_data.get('position', 'Resume')}",
                filename=f"boss_{boss_resume_data.get('boss_resume_id', 'unknown')}.txt",
                file_path="",  # BOSS简历没有文件路径
                content=content,
                name=boss_resume_data.get("name", ""),
                skills=skills_text if boss_resume_data.get("skills") else "",
                processing_status="completed",
                is_indexed=False
            )
            
            db.add(system_resume)
            db.commit()
            db.refresh(system_resume)
            
            logger.info(f"系统简历创建成功: {system_resume.id}")
            return system_resume
            
        except Exception as e:
            logger.error(f"创建系统简历失败: {str(e)}", exc_info=True)
            db.rollback()
            return None
    
    async def record_interaction(self, boss_resume_id: int, interaction_type: str, 
                               content: str, ai_decision: str, result: Dict[str, Any], 
                               db: Session) -> BOSSInteractionResponse:
        """记录BOSS互动"""
        try:
            interaction = BOSSInteraction(
                boss_resume_id=boss_resume_id,
                interaction_type=interaction_type,
                content=content,
                ai_decision=ai_decision,
                executed_at=datetime.now(),
                result=result,
                status="success" if result.get("success", False) else "failed"
            )
            
            db.add(interaction)
            db.commit()
            db.refresh(interaction)
            
            logger.info(f"BOSS互动记录成功: {interaction.id}")
            return BOSSInteractionResponse(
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
            
        except Exception as e:
            logger.error(f"记录BOSS互动失败: {str(e)}", exc_info=True)
            db.rollback()
            raise
    
    async def generate_ai_reply(self, candidate_info: Dict[str, Any], message_history: List[str]) -> str:
        """AI生成个性化回复"""
        try:
            # 构建上下文
            context_parts = []
            
            if candidate_info.get("name"):
                context_parts.append(f"候选人姓名: {candidate_info['name']}")
            
            if candidate_info.get("position"):
                context_parts.append(f"应聘职位: {candidate_info['position']}")
            
            if candidate_info.get("experience"):
                context_parts.append(f"工作经验: {candidate_info['experience']}")
            
            if candidate_info.get("skills"):
                skills_text = ", ".join(candidate_info["skills"])
                context_parts.append(f"技能: {skills_text}")
            
            context = "\n".join(context_parts)
            
            # 构建历史消息上下文
            history_context = ""
            if message_history:
                history_context = "\n\n历史消息:\n" + "\n".join(message_history[-5:])  # 最近5条消息
            
            # 生成回复
            prompt = f"""
你是一个专业的招聘HR，需要回复候选人的消息。

候选人信息：
{context}

{history_context}

请生成一个专业、友好、个性化的回复，要求：
1. 体现对候选人背景的了解
2. 表达对候选人的兴趣
3. 提供下一步的沟通建议
4. 保持专业和友好的语调
5. 回复长度控制在100字以内

回复：
"""
            
            reply = langchain_manager.answer_with_context("", prompt)
            logger.info("AI回复生成成功")
            return reply
            
        except Exception as e:
            logger.error(f"生成AI回复失败: {str(e)}", exc_info=True)
            return "感谢您的消息，我们会尽快与您联系。"
