#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对话API
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import json
import uuid
import logging

from app.core.database import get_db
from app.services.chat_service import ChatService
from app.services.multi_turn_rag_service import MultiTurnRAGService
from app.models.schemas import (
    ChatSessionCreate, ChatSessionResponse, ChatSessionList,
    ChatMessageRequest, ChatMessageResponse, ChatMessage
)

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/sessions", response_model=ChatSessionResponse)
async def create_session(
    session_data: ChatSessionCreate,
    db: Session = Depends(get_db)
):
    """创建新的对话会话"""
    try:
        chat_service = ChatService()
        session = chat_service.create_session(
            db=db,
            user_id=None,  # 暂时不区分用户
            title=session_data.title
        )
        return session
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions", response_model=List[ChatSessionResponse])
async def get_sessions(
    user_id: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """获取对话会话列表"""
    try:
        chat_service = ChatService()
        sessions = chat_service.get_sessions(
            db=db,
            user_id=user_id,
            limit=limit,
            offset=offset
        )
        return sessions
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """获取特定对话会话"""
    try:
        chat_service = ChatService()
        session = chat_service.get_session(db=db, session_id=session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        return session
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """删除对话会话"""
    try:
        chat_service = ChatService()
        success = chat_service.delete_session(db=db, session_id=session_id)
        if not success:
            raise HTTPException(status_code=404, detail="会话不存在")
        return {"message": "会话删除成功"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sessions/{session_id}/messages", response_model=ChatMessageResponse)
async def send_message(
    session_id: str,
    message_request: ChatMessageRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """发送消息到对话会话"""
    try:
        chat_service = ChatService()
        multi_turn_rag = MultiTurnRAGService()
        
        # 检查会话是否存在
        session = chat_service.get_session(db=db, session_id=session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        # 添加用户消息
        user_message = chat_service.add_message(
            db=db,
            session_id=session_id,
            role="user",
            content=message_request.content
        )
        
        # 获取对话历史
        chat_history = chat_service.get_chat_history(db=db, session_id=session_id)
        
        # 生成AI回答（优先使用MCP Agent）
        try:
            rag_result = await multi_turn_rag.answer_with_mcp(
                question=message_request.content,
                chat_history=chat_history,
                db=db
            )
        except Exception as e:
            # 如果MCP失败，回退到常规RAG或多跳检索
            logger.warning(f"MCP Agent失败，回退到RAG: {str(e)}")
            # 方案A：先提取查询意图，再判断多跳
            query_intent = multi_turn_rag.intent_processor.extract_query_intent(
                message_request.content,
                chat_history
            )
            # 基于意图判断是否需要多跳（可以复用意图信息）
            needs_multi_hop = multi_turn_rag._needs_multi_hop(
                message_request.content,
                query_intent=query_intent
            )
            if needs_multi_hop:
                logger.info(f"✅ 判断为多跳查询，使用多跳检索路径: \"{message_request.content}\"")
                rag_result = multi_turn_rag.answer_with_multi_hop(
                    question=message_request.content,
                    chat_history=chat_history,
                    query_intent=query_intent,
                    search_type="hybrid",
                    max_hops=3
                    # limit会自动根据问题类型动态确定
                )
            else:
                logger.info(f"✅ 判断为单跳查询，使用常规单次检索路径: \"{message_request.content}\"")
                rag_result = multi_turn_rag.answer_with_context(
                    question=message_request.content,
                    chat_history=chat_history,
                    query_intent=query_intent,
                    search_type="hybrid",
                    db=db
                    # limit会自动根据问题类型动态确定
                )
        
        # 添加AI回答
        ai_message = chat_service.add_message(
            db=db,
            session_id=session_id,
            role="assistant",
            content=rag_result["answer"],
            sources=rag_result["sources"]
        )
        
        return ChatMessageResponse(
            message=ai_message,
            session_id=session_id,
            sources=rag_result["sources"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sessions/{session_id}/stream")
async def stream_message(
    session_id: str,
    message_request: ChatMessageRequest,
    db: Session = Depends(get_db)
):
    """流式发送消息"""
    try:
        chat_service = ChatService()
        multi_turn_rag = MultiTurnRAGService()
        
        # 检查会话是否存在
        session = chat_service.get_session(db=db, session_id=session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        # 添加用户消息
        user_message = chat_service.add_message(
            db=db,
            session_id=session_id,
            role="user",
            content=message_request.content
        )
        
        # 获取对话历史
        chat_history = chat_service.get_chat_history(db=db, session_id=session_id)
        
        def generate_response():
            """生成流式响应"""
            try:
                # 发送开始标记
                message_id = str(uuid.uuid4())
                yield f"data: {json.dumps({'type': 'start', 'message_id': message_id})}\n\n"
                
                # 流式生成回答（支持BOSS指令生成）
                full_answer = ""
                stream_success = False
                try:
                    for chunk in multi_turn_rag.stream_answer_with_mcp(
                        question=message_request.content,
                        chat_history=chat_history,
                        db=db
                    ):
                        full_answer += chunk
                        yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                    stream_success = True
                except Exception as e:
                    # 如果流式MCP失败，回退到常规RAG或多跳检索
                    logger.warning(f"流式MCP失败，回退到RAG: {str(e)}")
                    try:
                        # 方案A：先提取查询意图，再判断多跳
                        query_intent = multi_turn_rag.intent_processor.extract_query_intent(
                            message_request.content,
                            chat_history
                        )
                        # 基于意图判断是否需要多跳（可以复用意图信息）
                        needs_multi_hop = multi_turn_rag._needs_multi_hop(
                            message_request.content,
                            query_intent=query_intent
                        )
                        if needs_multi_hop:
                            logger.info(f"✅ 流式判断为多跳查询，使用流式多跳检索路径: \"{message_request.content}\"")
                            for chunk in multi_turn_rag.stream_answer_with_multi_hop(
                                question=message_request.content,
                                chat_history=chat_history,
                                query_intent=query_intent,
                                search_type="hybrid",
                                max_hops=3
                                # limit会自动根据问题类型动态确定
                            ):
                                full_answer += chunk
                                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                        else:
                            logger.info(f"✅ 流式判断为单跳查询，使用常规流式单次检索路径: \"{message_request.content}\"")
                            for chunk in multi_turn_rag.stream_answer_with_context(
                                question=message_request.content,
                                chat_history=chat_history,
                                query_intent=query_intent,
                                search_type="hybrid",
                                db=db
                                # limit会自动根据问题类型动态确定
                            ):
                                full_answer += chunk
                                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                        stream_success = True
                    except Exception as fallback_error:
                        # 回退方案也失败，发送错误消息
                        logger.error(f"流式生成完全失败: {str(fallback_error)}", exc_info=True)
                        error_content = "抱歉，生成回答时出现连接错误，请稍后重试。"
                        full_answer = error_content
                        yield f"data: {json.dumps({'type': 'chunk', 'content': error_content})}\n\n"
                
                # 保存完整回答到数据库（即使出错也保存，避免数据丢失）
                try:
                    ai_message = chat_service.add_message(
                        db=db,
                        session_id=session_id,
                        role="assistant",
                        content=full_answer if full_answer else "生成失败"
                    )
                    
                    # 发送结束标记
                    yield f"data: {json.dumps({'type': 'end', 'message_id': ai_message.id})}\n\n"
                except Exception as save_error:
                    logger.error(f"保存消息失败: {str(save_error)}", exc_info=True)
                    # 即使保存失败，也发送结束标记，使用临时ID
                    yield f"data: {json.dumps({'type': 'end', 'message_id': message_id})}\n\n"
            
            except Exception as e:
                # 最外层错误处理
                logger.error(f"流式响应生成失败: {str(e)}", exc_info=True)
                error_msg = f"系统错误: {str(e)}"
                yield f"data: {json.dumps({'type': 'error', 'content': error_msg})}\n\n"
                # 确保发送结束标记，让前端知道流式响应已结束
                yield f"data: {json.dumps({'type': 'end', 'message_id': message_id})}\n\n"
        
        return StreamingResponse(
            generate_response(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessage])
async def get_messages(
    session_id: str,
    db: Session = Depends(get_db)
):
    """获取会话的所有消息"""
    try:
        chat_service = ChatService()
        session = chat_service.get_session(db=db, session_id=session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return session.messages
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))