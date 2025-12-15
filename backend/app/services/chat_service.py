#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

对话服务

"""


import uuid

import logging

from typing import List, Dict, Any, Optional, Generator

from sqlalchemy.orm import Session

from datetime import datetime


from app.models.chat import ChatSession, ChatMessage

from app.models.schemas import ChatMessage as ChatMessageSchema, ChatSessionResponse

# MultiTurnRAGService 已迁移到 multi_turn_rag_service.py
from app.services.multi_turn_rag_service import MultiTurnRAGService


# 配置日志

logger = logging.getLogger(__name__)


class ChatService:
    """对话服务"""
    
    def __init__(self):
        logger.info("ChatService初始化完成")
    
    def create_session(self, db: Session, user_id: Optional[str] = None, title: Optional[str] = None) -> ChatSessionResponse:
        """创建对话会话"""
        try:
            session_id = str(uuid.uuid4())
            session = ChatSession(
                id=session_id,
                user_id=user_id,
                title=title or "新对话",
                is_active=True
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            logger.info(f"创建对话会话: {session_id}")
            return ChatSessionResponse.model_validate(session)
        except Exception as e:
            logger.error(f"创建对话会话失败: {str(e)}", exc_info=True)
            db.rollback()
            raise
    
    def get_sessions(self, db: Session, user_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[ChatSessionResponse]:
        """获取对话会话列表"""
        try:
            query = db.query(ChatSession)
            if user_id:
                query = query.filter(ChatSession.user_id == user_id)
            query = query.filter(ChatSession.is_active == True)
            query = query.order_by(ChatSession.updated_at.desc())
            sessions = query.offset(offset).limit(limit).all()
            return [ChatSessionResponse.model_validate(session) for session in sessions]
        except Exception as e:
            logger.error(f"获取对话会话列表失败: {str(e)}", exc_info=True)
            raise

    def get_session(self, db: Session, session_id: str) -> Optional[ChatSessionResponse]:
        """获取特定对话会话"""
        try:
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                # 手动转换 messages，将 SQLAlchemy 模型转换为 Pydantic 模型
                messages = []
                if hasattr(session, 'messages') and session.messages:
                    for msg in session.messages:
                        message_dict = {
                            "id": msg.id,
                            "role": msg.role,
                            "content": msg.content,
                            "timestamp": msg.created_at,
                            "sources": msg.sources
                        }
                        messages.append(ChatMessageSchema.model_validate(message_dict))
                
                # 构建响应字典
                session_dict = {
                    "id": session.id,
                    "title": session.title,
                    "description": session.description,
                    "user_id": session.user_id,
                    "messages": messages,
                    "created_at": session.created_at,
                    "updated_at": session.updated_at,
                    "is_active": session.is_active
                }
                return ChatSessionResponse.model_validate(session_dict)
            return None
        except Exception as e:
            logger.error(f"获取对话会话失败: {str(e)}", exc_info=True)
            raise
    
    def delete_session(self, db: Session, session_id: str) -> bool:
        """删除对话会话"""
        try:
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                db.delete(session)
                db.commit()
                logger.info(f"删除对话会话: {session_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"删除对话会话失败: {str(e)}", exc_info=True)
            db.rollback()
            raise
    
    def add_message(self, db: Session, session_id: str, role: str, content: str, sources: Optional[List[Dict]] = None) -> ChatMessageSchema:
        """添加消息"""
        try:
            message_id = str(uuid.uuid4())
            message = ChatMessage(
                id=message_id,
                session_id=session_id,
                role=role,
                content=content,
                sources=sources
            )
            db.add(message)
            db.commit()
            db.refresh(message)
            logger.info(f"添加消息: {message_id}, 会话: {session_id}, 角色: {role}")
            # 将 SQLAlchemy 模型转换为字典，然后创建 Pydantic 模型
            message_dict = {
                "id": message.id,
                "role": message.role,
                "content": message.content,
                "timestamp": message.created_at,
                "sources": message.sources
            }
            return ChatMessageSchema.model_validate(message_dict)
        except Exception as e:
            logger.error(f"添加消息失败: {str(e)}", exc_info=True)
            db.rollback()
            raise
    
    def get_chat_history(self, db: Session, session_id: str) -> List[Dict[str, str]]:
        """获取对话历史"""
        try:
            messages = db.query(ChatMessage).filter(
                ChatMessage.session_id == session_id
            ).order_by(ChatMessage.created_at.asc()).all()
            
            history = []
            for msg in messages:
                history.append({
                    "role": msg.role,
                    "content": msg.content
                })
            return history
        except Exception as e:
            logger.error(f"获取对话历史失败: {str(e)}", exc_info=True)
            return []

# MultiTurnRAGService 已迁移到 multi_turn_rag_service.py

# MultiTurnRAGService 已迁移到 multi_turn_rag_service.py
# 保留此导入以保持向后兼容
