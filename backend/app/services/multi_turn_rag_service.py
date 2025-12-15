#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多轮对话RAG服务 - 主协调器
"""

import logging
from typing import List, Dict, Any, Optional, Generator
from sqlalchemy.orm import Session

from app.services.rag_service import RAGService
from app.services.intent_processor import IntentProcessor
from app.services.document_processor import DocumentProcessor
from app.services.boss_intent_service import BOSSIntentService
from app.services.langchain_manager import langchain_manager
from app.models.resume import Resume

logger = logging.getLogger(__name__)


class MultiTurnRAGService:
    """多轮对话RAG服务"""
    
    def __init__(
        self,
        rag_service: RAGService = None,
        intent_processor: IntentProcessor = None,
        document_processor: DocumentProcessor = None,
        boss_intent_service: BOSSIntentService = None
    ):
        self.rag_service = rag_service or RAGService()
        self.intent_processor = intent_processor or IntentProcessor()
        self.document_processor = document_processor or DocumentProcessor(
            rag_service=self.rag_service,
            intent_processor=self.intent_processor
        )
        self.boss_intent_service = boss_intent_service or BOSSIntentService()
        logger.info("MultiTurnRAGService初始化完成")
    
    def _needs_multi_hop(self, question: str, query_intent: Dict[str, Any] = None) -> bool:
        """判断是否需要多跳检索"""
        return self.intent_processor.needs_multi_hop(question, query_intent)
    
    async def answer_with_mcp(self, question: str, chat_history: List[Dict[str, str]], db: Session) -> Dict[str, Any]:
        """生成回答（包含BOSS指令）

        注意：此方法只处理BOSS操作，如果不是BOSS操作会抛出异常，由上层处理RAG查询
        """
        return await self.boss_intent_service.answer_with_mcp(question, chat_history, db)
    
    def stream_answer_with_mcp(self, question: str, chat_history: List[Dict[str, str]], db: Session) -> Generator[str, None, None]:
        """流式生成回答（包含BOSS指令）

        注意：此方法只处理BOSS操作，如果不是BOSS操作会抛出异常，由上层处理RAG查询
        """
        for chunk in self.boss_intent_service.stream_answer_with_mcp(question, chat_history, db):
            yield chunk
    
    def answer_with_context(self, question: str, chat_history: List[Dict[str, str]], search_type: str = "hybrid", limit: int = None, query_intent: Dict[str, Any] = None, db: Session = None) -> Dict[str, Any]:
        """基于上下文回答问题"""
        try:
            logger.info(f"开始基于上下文回答问题: {question}")
            
            # 如果没有提供意图，先提取
            if query_intent is None:
                query_intent = self.intent_processor.extract_query_intent(question, chat_history)
            
            filters = query_intent.get("filters", {})
            query_type = query_intent.get("query_type", "general")
            
            # 如果识别为 specific_person 但没有提取到姓名，尝试从问题或对话历史中提取
            if query_type == "specific_person" and not filters.get("name"):
                # 先尝试从问题中提取
                extracted_name = self.intent_processor.extract_name_from_question(question)
                if not extracted_name:
                    # 如果问题中没有，从对话历史中提取（处理代词指代）
                    extracted_name = self.intent_processor.extract_name_from_chat_history(chat_history)
                
                if extracted_name:
                    logger.info(f"提取到姓名: {extracted_name}")
                    filters["name"] = [extracted_name]
            
            # 如果识别为 specific_person 但没有提取到证书信息，尝试从问题中提取
            if query_type == "specific_person" and not filters.get("certificates"):
                # 检查问题中是否包含证书相关关键词
                if "西语证书" in question or "西班牙语" in question:
                    filters["certificates"] = ["西语证书"]
                    logger.info(f"从问题中提取到证书信息: 西语证书")
                elif "英语四级" in question:
                    filters["certificates"] = ["英语四级"]
                    logger.info(f"从问题中提取到证书信息: 英语四级")
                elif "英语六级" in question:
                    filters["certificates"] = ["英语六级"]
                    logger.info(f"从问题中提取到证书信息: 英语六级")
            
            # 如果识别为 attribute_filter 但没有提取到过滤条件，尝试从问题中提取
            if query_type == "attribute_filter" and not filters:
                # 检查问题中是否包含证书相关关键词
                if "西语证书" in question or "西班牙语" in question:
                    filters["certificates"] = ["西语证书"]
                    logger.info(f"从问题中提取到证书信息: 西语证书")
                elif "英语四级" in question:
                    filters["certificates"] = ["英语四级"]
                    logger.info(f"从问题中提取到证书信息: 英语四级")
                elif "英语六级" in question:
                    filters["certificates"] = ["英语六级"]
                    logger.info(f"从问题中提取到证书信息: 英语六级")
                # 可以继续添加其他属性提取逻辑（技能、城市等）
            
            # 如果没有指定limit，根据问题类型动态确定
            if limit is None:
                limit = self.intent_processor.determine_search_limit(question)
            
            # 根据意图选择检索策略
            if query_type == "specific_person" and filters.get("name"):
                # 查询特定人员 → 先从SQLite查询resume_id，然后精确查询
                person_name = filters["name"][0]
                logger.info(f"查询特定人员，使用姓名检索: {person_name}")
                
                # 优先使用数据库查询获取resume_id
                resume_id = None
                documents = []
                if db is not None:
                    resume = db.query(Resume).filter(Resume.name == person_name).first()
                    if resume:
                        resume_id = resume.id
                        logger.info(f"从数据库找到简历: {person_name}, resume_id={resume_id}, is_indexed={resume.is_indexed}")
                        if resume.is_indexed:
                            # 使用resume_id精确查询
                            documents = self.rag_service.search_by_resume_id(resume_id, limit * 2)
                        else:
                            logger.warning(f"简历未建立索引: resume_id={resume_id}，将回退到语义搜索")
                    else:
                        logger.warning(f"数据库中未找到姓名: {person_name}，将回退到语义搜索")
                
                # 如果数据库查询失败或简历未建立索引，回退到语义搜索
                if not documents:
                    logger.info(f"回退到语义搜索: {person_name}")
                    documents = self.rag_service.keyword_search(person_name, limit * 2)
            elif query_type == "attribute_filter" and filters:
                # 属性筛选 → 用属性关键词检索
                keywords = []
                if filters.get("certificates"):
                    keywords.extend(filters["certificates"])
                if filters.get("skills"):
                    keywords.extend(filters["skills"])
                if filters.get("city"):
                    keywords.extend(filters["city"])
                search_query = " ".join(keywords) if keywords else question
                logger.info(f"属性筛选查询，使用关键词检索: {search_query}")
                documents = self.rag_service.keyword_search(search_query, limit)
            else:
                # 其他情况 → 用原问题检索
                logger.info(f"常规查询，使用原问题检索")
                if search_type == "semantic":
                    documents = self.rag_service.semantic_search(question, limit)
                elif search_type == "keyword":
                    documents = self.rag_service.keyword_search(question, limit)
                else:
                    documents = self.rag_service.hybrid_search(question, limit)
            
            # 如果检索结果为0，尝试用姓名检索（如果是 specific_person）
            if not documents:
                if query_type == "specific_person":
                    # 尝试从问题中提取姓名并检索
                    person_name = None
                    if filters.get("name"):
                        person_name = filters["name"][0]
                    else:
                        person_name = self.intent_processor.extract_name_from_question(question)
                    
                    if person_name:
                        logger.info(f"检索结果为0，尝试用姓名单独检索: {person_name}")
                        name_documents = self.rag_service.keyword_search(person_name, limit * 2)
                        if name_documents:
                            documents = name_documents
                            logger.info(f"用姓名检索找到 {len(documents)} 个文档，继续过滤")
                        else:
                            return {
                                "answer": f"我无法找到关于{person_name}的相关信息。",
                                "sources": [],
                                "search_type": search_type,
                                "total_sources": 0
                            }
                    else:
                        return {
                            "answer": "我无法找到相关的信息来回答这个问题。",
                            "sources": [],
                            "search_type": search_type,
                            "total_sources": 0
                        }
                else:
                    return {
                        "answer": "我无法找到相关的信息来回答这个问题。",
                        "sources": [],
                        "search_type": search_type,
                        "total_sources": 0
                    }
            
            # 过滤文档并格式化上下文（传递意图，避免重复提取）
            context, filtered_documents, filter_info = self.document_processor.filter_and_format_documents(
                documents, 
                question, 
                query_intent=query_intent,
                chat_history=chat_history
            )
            
            if not filtered_documents:
                # 使用已提取的意图，避免重复提取
                filters = query_intent.get("filters", {})
                query_type = query_intent.get("query_type", "general")
                
                # 对于特定人员的查询，如果找到了该人员的简历但没有匹配的属性，明确回答"没有"
                if query_type == "specific_person" and filters.get("name"):
                    person_name = filters["name"][0]
                    if filter_info.get("has_person_resume"):
                        # 找到了该人员的简历，但没有匹配的属性
                        if filters.get("certificates"):
                            cert_name = filters["certificates"][0]
                            answer = f"{person_name}没有{cert_name}。"
                        elif filters.get("skills"):
                            skill_name = filters["skills"][0]
                            answer = f"{person_name}没有{skill_name}技能。"
                        else:
                            answer = f"根据{person_name}的简历，没有找到符合查询条件的信息。"
                    else:
                        # 根本没有找到该人员的简历
                        answer = f"我无法找到关于{person_name}的相关信息。"
                elif filters.get("name"):
                    answer = f"我无法找到关于{filters['name'][0]}的相关信息。"
                elif filters:
                    answer = "我无法找到符合您查询条件的简历信息。"
                else:
                    answer = "我无法找到相关的信息来回答这个问题。"
                
                return {
                    "answer": answer,
                    "sources": [],
                    "search_type": search_type,
                    "total_sources": 0
                }
            
            # 构建对话历史上下文
            history_context = self._format_chat_history(chat_history)
            
            # 生成答案
            full_context = context + history_context
            logger.info(f"传递给LLM的上下文长度: {len(full_context)} 字符")
            
            prompt = langchain_manager.get_rag_answer_prompt()
            llm = langchain_manager.get_chat_model()
            chain = prompt | llm
            
            response = chain.invoke({
                "question": question,
                "context": full_context
            })
            
            answer = response.content.strip()
            
            # 构建来源信息
            sources = []
            seen_resume_ids = set()
            for doc in filtered_documents:
                metadata = doc.get('metadata', {})
                resume_id = metadata.get('resume_id')
                if resume_id and resume_id not in seen_resume_ids:
                    seen_resume_ids.add(resume_id)
                    sources.append({
                        "title": metadata.get('title', '未知'),
                        "filename": metadata.get('filename', '未知'),
                        "resume_id": resume_id,
                        "relevance": 1.0 - doc.get('distance', 0)
                    })
            
            result = {
                "answer": answer,
                "sources": sources,
                "search_type": search_type,
                "total_sources": len(sources)
            }
            
            logger.info(f"基于上下文回答完成，使用了 {len(sources)} 个来源")
            return result
            
        except Exception as e:
            logger.error(f"基于上下文回答失败: {str(e)}", exc_info=True)
            return {
                "answer": "抱歉，处理您的问题时出现了错误。",
                "sources": [],
                "search_type": search_type
            }
    
    def stream_answer_with_context(self, question: str, chat_history: List[Dict[str, str]], search_type: str = "hybrid", limit: int = None, query_intent: Dict[str, Any] = None, db: Session = None) -> Generator[str, None, None]:
        """流式回答（生成器）"""
        try:
            logger.info(f"开始流式多轮对话回答: {question}")
            
            # 如果没有提供意图，先提取
            if query_intent is None:
                query_intent = self.intent_processor.extract_query_intent(question, chat_history)
            
            filters = query_intent.get("filters", {})
            query_type = query_intent.get("query_type", "general")
            
            # 如果识别为 specific_person 但没有提取到姓名，尝试从问题或对话历史中提取
            if query_type == "specific_person" and not filters.get("name"):
                # 先尝试从问题中提取
                extracted_name = self.intent_processor.extract_name_from_question(question)
                if not extracted_name:
                    # 如果问题中没有，从对话历史中提取（处理代词指代）
                    extracted_name = self.intent_processor.extract_name_from_chat_history(chat_history)
                
                if extracted_name:
                    logger.info(f"提取到姓名: {extracted_name}")
                    filters["name"] = [extracted_name]
            
            # 如果识别为 specific_person 但没有提取到证书信息，尝试从问题中提取
            if query_type == "specific_person" and not filters.get("certificates"):
                # 检查问题中是否包含证书相关关键词
                if "西语证书" in question or "西班牙语" in question:
                    filters["certificates"] = ["西语证书"]
                    logger.info(f"从问题中提取到证书信息: 西语证书")
                elif "英语四级" in question:
                    filters["certificates"] = ["英语四级"]
                    logger.info(f"从问题中提取到证书信息: 英语四级")
                elif "英语六级" in question:
                    filters["certificates"] = ["英语六级"]
                    logger.info(f"从问题中提取到证书信息: 英语六级")
            
            # 如果识别为 attribute_filter 但没有提取到过滤条件，尝试从问题中提取
            if query_type == "attribute_filter" and not filters:
                # 检查问题中是否包含证书相关关键词
                if "西语证书" in question or "西班牙语" in question:
                    filters["certificates"] = ["西语证书"]
                    logger.info(f"从问题中提取到证书信息: 西语证书")
                elif "英语四级" in question:
                    filters["certificates"] = ["英语四级"]
                    logger.info(f"从问题中提取到证书信息: 英语四级")
                elif "英语六级" in question:
                    filters["certificates"] = ["英语六级"]
                    logger.info(f"从问题中提取到证书信息: 英语六级")
                # 可以继续添加其他属性提取逻辑（技能、城市等）
            
            # 如果没有指定limit，根据问题类型动态确定
            if limit is None:
                limit = self.intent_processor.determine_search_limit(question)
            
            # 根据意图选择检索策略
            if query_type == "specific_person" and filters.get("name"):
                # 查询特定人员 → 先从SQLite查询resume_id，然后精确查询
                person_name = filters["name"][0]
                logger.info(f"查询特定人员，使用姓名检索: {person_name}")
                
                # 优先使用数据库查询获取resume_id
                resume_id = None
                documents = []
                if db is not None:
                    resume = db.query(Resume).filter(Resume.name == person_name).first()
                    if resume:
                        resume_id = resume.id
                        logger.info(f"从数据库找到简历: {person_name}, resume_id={resume_id}, is_indexed={resume.is_indexed}")
                        if resume.is_indexed:
                            # 使用resume_id精确查询
                            documents = self.rag_service.search_by_resume_id(resume_id, limit * 2)
                        else:
                            logger.warning(f"简历未建立索引: resume_id={resume_id}，将回退到语义搜索")
                    else:
                        logger.warning(f"数据库中未找到姓名: {person_name}，将回退到语义搜索")
                
                # 如果数据库查询失败或简历未建立索引，回退到语义搜索
                if not documents:
                    logger.info(f"回退到语义搜索: {person_name}")
                    documents = self.rag_service.keyword_search(person_name, limit * 2)
            elif query_type == "attribute_filter" and filters:
                # 属性筛选 → 用属性关键词检索
                keywords = []
                if filters.get("certificates"):
                    keywords.extend(filters["certificates"])
                if filters.get("skills"):
                    keywords.extend(filters["skills"])
                if filters.get("city"):
                    keywords.extend(filters["city"])
                search_query = " ".join(keywords) if keywords else question
                logger.info(f"属性筛选查询，使用关键词检索: {search_query}")
                documents = self.rag_service.keyword_search(search_query, limit)
            else:
                # 其他情况 → 用原问题检索
                logger.info(f"常规查询，使用原问题检索")
                if search_type == "semantic":
                    documents = self.rag_service.semantic_search(question, limit)
                elif search_type == "keyword":
                    documents = self.rag_service.keyword_search(question, limit)
                else:
                    documents = self.rag_service.hybrid_search(question, limit)
            
            # 如果检索结果为0，尝试用姓名检索（如果是 specific_person）
            if not documents:
                if query_type == "specific_person":
                    # 尝试从问题中提取姓名并检索
                    person_name = None
                    if filters.get("name"):
                        person_name = filters["name"][0]
                    else:
                        person_name = self.intent_processor.extract_name_from_question(question)
                    
                    if person_name:
                        logger.info(f"检索结果为0，尝试用姓名单独检索: {person_name}")
                        name_documents = self.rag_service.keyword_search(person_name, limit * 2)
                        if name_documents:
                            documents = name_documents
                            logger.info(f"用姓名检索找到 {len(documents)} 个文档，继续过滤")
                        else:
                            yield f"我无法找到关于{person_name}的相关信息。"
                            return
                    else:
                        yield "我无法找到相关的信息来回答这个问题。"
                        return
                else:
                    yield "我无法找到相关的信息来回答这个问题。"
                    return
            
            # 过滤文档并格式化上下文（传递意图，避免重复提取）
            context, filtered_documents, filter_info = self.document_processor.filter_and_format_documents(
                documents, 
                question, 
                query_intent=query_intent,
                chat_history=chat_history
            )
            
            if not filtered_documents:
                # 使用已提取的意图，避免重复提取
                
                # 对于特定人员的查询，如果找到了该人员的简历但没有匹配的属性，明确回答"没有"
                if query_type == "specific_person" and filters.get("name"):
                    person_name = filters["name"][0]
                    if filter_info.get("has_person_resume"):
                        # 找到了该人员的简历，但没有匹配的属性
                        if filters.get("certificates"):
                            cert_name = filters["certificates"][0]
                            yield f"{person_name}没有{cert_name}。"
                        elif filters.get("skills"):
                            skill_name = filters["skills"][0]
                            yield f"{person_name}没有{skill_name}技能。"
                        else:
                            yield f"根据{person_name}的简历，没有找到符合查询条件的信息。"
                    else:
                        # 根本没有找到该人员的简历
                        yield f"我无法找到关于{person_name}的相关信息。"
                elif filters.get("name"):
                    yield f"我无法找到关于{filters['name'][0]}的相关信息。"
                elif filters:
                    yield "我无法找到符合您查询条件的简历信息。"
                else:
                    yield "我无法找到相关的信息来回答这个问题。"
                return
            
            # 构建对话历史上下文
            history_context = self._format_chat_history(chat_history)
            
            # 流式生成答案
            full_context = context + history_context
            logger.info(f"流式传递给LLM的上下文长度: {len(full_context)} 字符")
            
            prompt = langchain_manager.get_rag_answer_prompt()
            llm = langchain_manager.get_chat_model()
            chain = prompt | llm
            
            for chunk in chain.stream({
                "question": question,
                "context": full_context
            }):
                if hasattr(chunk, 'content') and chunk.content:
                    yield chunk.content
            
            logger.info("流式生成回答完成")
            
        except Exception as e:
            logger.error(f"流式回答失败: {str(e)}", exc_info=True)
            yield "抱歉，处理您的问题时出现了错误。"
    
    def answer_with_multi_hop(self, question: str, chat_history: List[Dict[str, str]], search_type: str = "hybrid", max_hops: int = 3, limit: int = None, query_intent: Dict[str, Any] = None) -> Dict[str, Any]:
        """多跳检索回答"""
        try:
            logger.info(f"开始多跳检索回答: {question}")
            
            # 如果没有提供意图，先提取
            if query_intent is None:
                query_intent = self.intent_processor.extract_query_intent(question, chat_history)
            
            filters = query_intent.get("filters", {})
            query_type = query_intent.get("query_type", "general")
            
            # 如果没有指定limit，根据问题类型动态确定
            if limit is None:
                limit = self.intent_processor.determine_search_limit(question)
            
            # 执行多跳检索
            documents = self.rag_service.multi_hop_search(
                query=question,
                max_hops=max_hops,
                limit_per_hop=limit,
                search_type=search_type
            )
            
            # 如果检索结果为0，直接根据意图生成回答
            if not documents:
                if query_type == "specific_person" and filters.get("name"):
                    person_name = filters["name"][0]
                    return {
                        "answer": f"我无法找到关于{person_name}的相关信息。",
                        "sources": [],
                        "search_type": search_type,
                        "total_sources": 0
                    }
                else:
                    return {
                        "answer": "我无法找到相关的信息来回答这个问题。",
                        "sources": [],
                        "search_type": search_type,
                        "total_sources": 0
                    }
            
            # 过滤文档并格式化上下文（传递意图，避免重复提取）
            context, filtered_documents, filter_info = self.document_processor.filter_and_format_documents(
                documents, 
                question, 
                query_intent=query_intent,
                chat_history=chat_history
            )
            
            if not filtered_documents:
                # 使用已提取的意图，避免重复提取
                
                # 对于特定人员的查询，如果找到了该人员的简历但没有匹配的属性，明确回答"没有"
                if query_type == "specific_person" and filters.get("name"):
                    person_name = filters["name"][0]
                    if filter_info.get("has_person_resume"):
                        # 找到了该人员的简历，但没有匹配的属性
                        if filters.get("certificates"):
                            cert_name = filters["certificates"][0]
                            answer = f"{person_name}没有{cert_name}。"
                        elif filters.get("skills"):
                            skill_name = filters["skills"][0]
                            answer = f"{person_name}没有{skill_name}技能。"
                        else:
                            answer = f"根据{person_name}的简历，没有找到符合查询条件的信息。"
                    else:
                        # 根本没有找到该人员的简历
                        answer = f"我无法找到关于{person_name}的相关信息。"
                elif filters.get("name"):
                    answer = f"我无法找到关于{filters['name'][0]}的相关信息。"
                elif filters:
                    answer = "我无法找到符合您查询条件的简历信息。"
                else:
                    answer = "我无法找到相关的信息来回答这个问题。"
                
                return {
                    "answer": answer,
                    "sources": [],
                    "search_type": search_type,
                    "total_sources": 0
                }
            
            # 构建对话历史上下文
            history_context = self._format_chat_history(chat_history)
            
            # 生成答案
            full_context = context + history_context
            logger.info(f"传递给LLM的上下文长度: {len(full_context)} 字符")
            
            prompt = langchain_manager.get_rag_answer_prompt()
            llm = langchain_manager.get_chat_model()
            chain = prompt | llm
            
            response = chain.invoke({
                "question": question,
                "context": full_context
            })
            
            answer = response.content.strip()
            
            # 构建来源信息
            sources = []
            seen_resume_ids = set()
            for doc in filtered_documents:
                metadata = doc.get('metadata', {})
                resume_id = metadata.get('resume_id')
                if resume_id and resume_id not in seen_resume_ids:
                    seen_resume_ids.add(resume_id)
                    sources.append({
                        "title": metadata.get('title', '未知'),
                        "filename": metadata.get('filename', '未知'),
                        "resume_id": resume_id,
                        "relevance": 1.0 - doc.get('distance', 0)
                    })
            
            result = {
                "answer": answer,
                "sources": sources,
                "search_type": search_type,
                "total_sources": len(sources)
            }
            
            logger.info(f"多轮对话回答完成，使用了 {len(sources)} 个来源")
            return result
                
        except Exception as e:
            logger.error(f"多轮对话回答失败: {str(e)}", exc_info=True)
            return {
                "answer": "抱歉，处理您的问题时出现了错误。",
                "sources": [],
                "search_type": search_type
            }

    def stream_answer_with_multi_hop(self, question: str, chat_history: List[Dict[str, str]], search_type: str = "hybrid", max_hops: int = 3, limit: int = None, query_intent: Dict[str, Any] = None) -> Generator[str, None, None]:
        """流式多跳检索回答"""
        try:
            logger.info(f"开始流式多跳检索回答: {question}")
            
            # 如果没有提供意图，先提取
            if query_intent is None:
                query_intent = self.intent_processor.extract_query_intent(question, chat_history)
            
            filters = query_intent.get("filters", {})
            query_type = query_intent.get("query_type", "general")
            
            # 如果没有指定limit，根据问题类型动态确定
            if limit is None:
                limit = self.intent_processor.determine_search_limit(question)
            
            # 执行多跳检索
            documents = self.rag_service.multi_hop_search(
                query=question,
                max_hops=max_hops,
                limit_per_hop=limit,
                search_type=search_type
            )
            
            # 如果检索结果为0，直接根据意图生成回答
            if not documents:
                if query_type == "specific_person" and filters.get("name"):
                    person_name = filters["name"][0]
                    yield f"我无法找到关于{person_name}的相关信息。"
                    return
                else:
                    yield "我无法找到相关的信息来回答这个问题。"
                    return
            
            # 过滤文档并格式化上下文（传递意图，避免重复提取）
            context, filtered_documents, filter_info = self.document_processor.filter_and_format_documents(
                documents, 
                question, 
                query_intent=query_intent,
                chat_history=chat_history
            )
            
            if not filtered_documents:
                # 使用已提取的意图，避免重复提取
                
                # 对于特定人员的查询，如果找到了该人员的简历但没有匹配的属性，明确回答"没有"
                if query_type == "specific_person" and filters.get("name"):
                    person_name = filters["name"][0]
                    if filter_info.get("has_person_resume"):
                        # 找到了该人员的简历，但没有匹配的属性
                        if filters.get("certificates"):
                            cert_name = filters["certificates"][0]
                            yield f"{person_name}没有{cert_name}。"
                        elif filters.get("skills"):
                            skill_name = filters["skills"][0]
                            yield f"{person_name}没有{skill_name}技能。"
                        else:
                            yield f"根据{person_name}的简历，没有找到符合查询条件的信息。"
                    else:
                        # 根本没有找到该人员的简历
                        yield f"我无法找到关于{person_name}的相关信息。"
                elif filters.get("name"):
                    yield f"我无法找到关于{filters['name'][0]}的相关信息。"
                elif filters:
                    yield "我无法找到符合您查询条件的简历信息。"
                else:
                    yield "我无法找到相关的信息来回答这个问题。"
                return
            
            # 构建对话历史上下文
            history_context = self._format_chat_history(chat_history)
            
            # 流式生成答案
            full_context = context + history_context
            logger.info(f"流式传递给LLM的上下文长度: {len(full_context)} 字符")
            
            prompt = langchain_manager.get_rag_answer_prompt()
            llm = langchain_manager.get_chat_model()
            chain = prompt | llm
            
            for chunk in chain.stream({
                "question": question,
                "context": full_context
            }):
                if hasattr(chunk, 'content') and chunk.content:
                    yield chunk.content
            
            logger.info("流式多跳检索回答完成")
                    
        except Exception as e:
            logger.error(f"流式多跳检索回答失败: {str(e)}", exc_info=True)
            yield "抱歉，处理您的问题时出现了错误。"
    
    def _format_chat_history(self, chat_history: List[Dict[str, str]]) -> str:
        """格式化对话历史为文本
        
        注意：对话历史仅用于理解代词指代（如"他"、"她"指代谁），
        回答时应该只基于当前问题检索到的简历片段，不要引用历史对话中的信息。
        """
        if not chat_history:
            return ""
        
        history_context = "\n\n[对话历史 - 仅用于理解代词指代，回答时不要引用历史信息]\n"
        for msg in chat_history[-6:]:  # 只取最近6轮对话
            role_name = "用户" if msg["role"] == "user" else "助手"
            history_context += f"{role_name}: {msg['content']}\n"
        
        return history_context

