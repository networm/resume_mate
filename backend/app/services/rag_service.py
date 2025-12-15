#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG（检索增强生成）服务
"""

import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
import chromadb
from chromadb.config import Settings

from app.core.config import settings
from app.services.langchain_manager import langchain_manager

# 配置日志
logger = logging.getLogger(__name__)

class RAGService:
    """RAG服务"""
    
    def __init__(self):
        try:
            logger.info("开始初始化RAGService")
            
            # 初始化ChromaDB
            logger.info(f"初始化ChromaDB，路径: {settings.CHROMA_PERSIST_DIRECTORY}")
            self.chroma_client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIRECTORY,
                settings=Settings(anonymized_telemetry=False)
            )
            logger.info("ChromaDB客户端初始化成功")
            
            # 获取集合
            self.collection = self.chroma_client.get_collection("resume_knowledge_base")
            
            # 初始化关键词扩展词典
            self._init_keyword_expansion()
            
            logger.info("RAGService初始化完成")
            
        except Exception as e:
            logger.error(f"RAGService初始化失败: {str(e)}", exc_info=True)
            raise
    
    def _init_keyword_expansion(self):
        """初始化关键词扩展词典"""
        self.keyword_expansions = {
            # 语言证书相关
            "西语": ["西班牙语", "西语", "EEE-4", "西班牙语专业四级", "西班牙语专业八级"],
            "西语证书": ["西班牙语证书", "西班牙语专业四级", "西班牙语专业八级", "EEE-4", "西语专业四级", "西语专业八级", "西班牙语 专业四级", "西语 专业四级", "Dele", "DELE"],
            "英语": ["英语", "CET-4", "CET-6", "大学英语四级", "大学英语六级", "英语四级", "英语六级"],
            "英语证书": ["英语证书", "CET-4", "CET-6", "大学英语四级", "大学英语六级", "英语四级", "英语六级"],
            "日语": ["日语", "N1", "N2", "N3", "日语N1", "日语N2"],
            "法语": ["法语", "法语四级", "法语八级", "TCF", "DELF"],
            "德语": ["德语", "德语四级", "德语八级", "TestDaF"],
            
            # 技能相关
            "python": ["Python", "python", "PYTHON"],
            "java": ["Java", "java", "JAVA"],
            "golang": ["Golang", "Go语言", "Go", "golang"],
            "前端": ["前端开发", "前端", "Frontend", "前端工程师"],
            "后端": ["后端开发", "后端", "Backend", "后端工程师"],
            "全栈": ["全栈开发", "全栈", "Full Stack", "全栈工程师"],
            
            # 学历相关
            "本科": ["本科", "学士", "大学", "本科毕业"],
            "硕士": ["硕士", "研究生", "硕士研究生"],
            "博士": ["博士", "博士研究生"],
        }
    
    def _expand_keywords(self, query: str) -> str:
        """扩展查询关键词，提高匹配率"""
        try:
            query_lower = query.lower()
            
            # 识别并保留重要实体（姓名等）
            # 使用简单的启发式规则：2-4个中文字符，可能是姓名
            import re
            name_pattern = r'[\u4e00-\u9fa5]{2,4}'
            potential_names = re.findall(name_pattern, query)
            
            # 过滤掉常见的非姓名词汇
            common_words = ['是否', '有没有', '什么', '哪个', '哪些', '多少', '几份', '几个', 
                          '给我', '显示', '列出', '查询', '查找', '搜索', '简历', '证书',
                          '技能', '经验', '学历', '教育', '工作', '公司', '职位']
            names = [name for name in potential_names if name not in common_words and len(name) >= 2]
            
            # 检查是否包含可扩展的关键词
            expanded_terms = []
            has_expansion = False
            
            for keyword, expansions in self.keyword_expansions.items():
                if keyword in query_lower:
                    has_expansion = True
                    # 添加扩展词
                    for expansion in expansions:
                        if expansion.lower() not in query_lower:
                            expanded_terms.append(expansion)
            
            # 如果找到扩展词，构建扩展查询
            if has_expansion and expanded_terms:
                # 保留原始查询，特别是姓名
                if names:
                    # 如果包含姓名，优先保留姓名，然后添加扩展词
                    expanded_query = f"{query} {' '.join(expanded_terms)}"
                else:
                    # 如果没有姓名，直接组合
                    expanded_query = f"{query} {' '.join(expanded_terms)}"
                
                logger.info(f"关键词扩展: {query} -> {expanded_query}")
                return expanded_query
            
            return query
            
        except Exception as e:
            logger.warning(f"关键词扩展失败: {str(e)}，返回原始查询")
            return query
    
    def semantic_search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """语义搜索"""
        try:
            logger.info(f"开始语义搜索: {query}")
            
            # 对于包含姓名和属性的查询（如"X是否有Y"），提高检索数量以确保找到相关文档
            # 识别可能包含姓名的查询
            import re
            name_pattern = r'[\u4e00-\u9fa5]{2,4}'
            potential_names = re.findall(name_pattern, query)
            common_words = ['是否', '有没有', '什么', '哪个', '哪些', '多少', '几份', '几个', 
                          '给我', '显示', '列出', '查询', '查找', '搜索', '简历', '证书',
                          '技能', '经验', '学历', '教育', '工作', '公司', '职位']
            names = [name for name in potential_names if name not in common_words and len(name) >= 2]
            
            # 如果查询包含姓名和属性（如证书），增加检索数量
            search_limit = limit * 2 if names and any(keyword in query.lower() for keyword in ['证书', '技能', '经验', '学历']) else limit
            
            # 生成查询向量
            embeddings_model = langchain_manager.get_embeddings()
            query_embedding = embeddings_model.embed_query(query)
            
            # 在ChromaDB中搜索
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=search_limit
            )
            
            # 格式化结果
            documents = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    documents.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {},
                        "distance": results['distances'][0][i] if results['distances'] and results['distances'][0] else 0
                    })
            
            # 如果检索了更多结果，只返回前limit个
            documents = documents[:limit]
            
            logger.info(f"语义搜索完成，找到 {len(documents)} 个相关文档")
            return documents
            
        except Exception as e:
            logger.error(f"语义搜索失败: {str(e)}", exc_info=True)
            return []
    
    def keyword_search(self, query: str, limit: int = 5, resume_id: int = None) -> List[Dict[str, Any]]:
        """关键词搜索
        
        Args:
            query: 查询文本
            limit: 返回结果数量限制
            resume_id: 可选的resume_id，用于精确过滤
        """
        try:
            logger.info(f"开始关键词搜索: {query}, resume_id={resume_id}")
            
            # 扩展关键词以提高匹配率
            expanded_query = self._expand_keywords(query)
            
            # 生成查询向量（使用与索引时相同的嵌入模型）
            embeddings_model = langchain_manager.get_embeddings()
            query_embedding = embeddings_model.embed_query(expanded_query)
            
            # 构建where条件（如果提供了resume_id）
            where_clause = None
            if resume_id is not None:
                where_clause = {"resume_id": resume_id}
                logger.info(f"使用resume_id精确过滤: {resume_id}")
            
            # 在ChromaDB中搜索（使用嵌入向量而不是文本）
            # 对于扩展查询，检索更多结果以便后续去重和筛选
            search_limit = limit * 2 if expanded_query != query else limit
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=search_limit,
                where=where_clause
            )
            
            # 格式化结果
            documents = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    documents.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {},
                        "distance": results['distances'][0][i] if results['distances'] and results['distances'][0] else 0
                    })
            
            # 如果检索了更多结果，只返回前limit个
            documents = documents[:limit]
            
            logger.info(f"关键词搜索完成，找到 {len(documents)} 个相关文档")
            return documents
            
        except Exception as e:
            logger.error(f"关键词搜索失败: {str(e)}", exc_info=True)
            return []
    
    def search_by_resume_id(self, resume_id: int, limit: int = 100) -> List[Dict[str, Any]]:
        """通过resume_id精确查询所有相关文档片段"""
        try:
            logger.info(f"通过resume_id查询: {resume_id}")
            
            # 使用where条件精确查询
            results = self.collection.get(
                where={"resume_id": resume_id},
                limit=limit
            )
            
            # 格式化结果
            documents = []
            if results['documents']:
                for i, doc in enumerate(results['documents']):
                    documents.append({
                        "content": doc,
                        "metadata": results['metadatas'][i] if results['metadatas'] else {},
                        "distance": 0  # 精确匹配，距离为0
                    })
            
            logger.info(f"通过resume_id查询完成，找到 {len(documents)} 个文档片段")
            return documents
            
        except Exception as e:
            logger.error(f"通过resume_id查询失败: {str(e)}", exc_info=True)
            return []
    
    def hybrid_search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """混合搜索（语义+关键词）"""
        try:
            logger.info(f"开始混合搜索: {query}")
            
            # 根据limit动态调整检索数量
            # 对于全面检索（limit>=20），增加每个子搜索的数量
            search_limit = limit if limit <= 10 else limit * 2
            
            # 语义搜索
            semantic_results = self.semantic_search(query, search_limit)
            
            # 关键词搜索（已包含关键词扩展）
            keyword_results = self.keyword_search(query, search_limit)
            
            # 合并结果并去重（使用resume_id去重，而不是content）
            # 这样可以避免同一份简历的不同片段被当作不同结果
            seen_resume_ids = set()
            seen_content = set()
            unique_results = []
            
            for result in semantic_results + keyword_results:
                # 优先使用resume_id去重
                metadata = result.get('metadata', {})
                resume_id = metadata.get('resume_id')
                content = result.get('content', '')
                
                # 如果resume_id存在，使用resume_id去重
                if resume_id and resume_id not in seen_resume_ids:
                    seen_resume_ids.add(resume_id)
                    unique_results.append(result)
                # 如果resume_id不存在，使用content去重
                elif content and content not in seen_content:
                    seen_content.add(content)
                    unique_results.append(result)
            
            # 按距离排序（距离越小，相关性越高）
            unique_results.sort(key=lambda x: x.get('distance', 1))
            
            logger.info(f"混合搜索完成，找到 {len(unique_results)} 个唯一文档，返回前 {limit} 个")
            return unique_results[:limit]
            
        except Exception as e:
            logger.error(f"混合搜索失败: {str(e)}", exc_info=True)
            return []
    
    def multi_hop_search(
        self, 
        query: str, 
        max_hops: int = 3, 
        limit_per_hop: int = 5,
        search_type: str = "hybrid"
    ) -> List[Dict[str, Any]]:
        """多跳检索：迭代式检索策略"""
        try:
            logger.info(f"开始多跳检索: {query}, 最大跳数: {max_hops}")
            
            all_documents = []
            seen_content = set()
            current_query = query
            accumulated_context = ""
            
            for hop in range(max_hops):
                logger.info(f"第 {hop + 1} 跳检索: {current_query}")
                
                # 执行检索
                if search_type == "semantic":
                    documents = self.semantic_search(current_query, limit_per_hop)
                elif search_type == "keyword":
                    documents = self.keyword_search(current_query, limit_per_hop)
                else:
                    documents = self.hybrid_search(current_query, limit_per_hop)
                
                if not documents:
                    logger.info(f"第 {hop + 1} 跳未找到相关文档，停止检索")
                    break
                
                # 去重并添加到结果集
                for doc in documents:
                    if doc['content'] not in seen_content:
                        seen_content.add(doc['content'])
                        all_documents.append(doc)
                
                # 更新累积上下文
                new_context = "\n\n".join([doc['content'] for doc in documents])
                accumulated_context += f"\n\n[第{hop + 1}跳检索结果]\n{new_context}"
                
                # 判断是否需要继续检索
                if hop < max_hops - 1:
                    # 使用LLM判断是否需要继续检索，并生成下一跳的查询
                    should_continue, next_query = self._determine_next_hop(
                        original_query=query,
                        current_context=accumulated_context,
                        hop_number=hop + 1
                    )
                    
                    if not should_continue:
                        logger.info(f"LLM判断第 {hop + 1} 跳后已获得足够信息，停止检索")
                        break
                    
                    current_query = next_query
                else:
                    logger.info(f"已达到最大跳数 {max_hops}，停止检索")
            
            # 按相关性排序
            all_documents.sort(key=lambda x: x.get('distance', 1))
            
            logger.info(f"多跳检索完成，共找到 {len(all_documents)} 个唯一文档")
            return all_documents[:limit_per_hop * max_hops]
            
        except Exception as e:
            logger.error(f"多跳检索失败: {str(e)}", exc_info=True)
            return []
    
    def _determine_next_hop(
        self, 
        original_query: str, 
        current_context: str, 
        hop_number: int
    ) -> tuple[bool, str]:
        """判断是否需要继续检索，并生成下一跳的查询"""
        try:
            llm = langchain_manager.get_chat_model()
            
            prompt_template = """你是一个智能检索助手。根据原始问题和已检索到的上下文，判断是否需要进一步检索，并生成下一跳的检索查询。

原始问题：{original_query}

已检索到的上下文：
{current_context}

当前检索轮次：第 {hop_number} 跳

请分析：
1. 当前上下文是否已经足够回答原始问题？
2. 如果不够，需要检索什么额外信息？

请以JSON格式返回：
{{
    "need_continue": true/false,
    "next_query": "下一跳的检索查询（如果需要继续检索）",
    "reason": "判断理由"
}}

只返回JSON，不要其他内容。"""

            # 限制上下文长度，避免过长
            context_preview = current_context[:2000] if len(current_context) > 2000 else current_context
            
            prompt = prompt_template.format(
                original_query=original_query,
                current_context=context_preview,
                hop_number=hop_number
            )
            
            response = llm.invoke(prompt)
            
            import json
            # 尝试提取JSON（可能包含markdown代码块）
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            result = json.loads(content)
            
            need_continue = result.get("need_continue", False)
            next_query = result.get("next_query", "")
            
            logger.info(f"第 {hop_number} 跳判断: 需要继续={need_continue}, 下一查询={next_query}")
            
            return need_continue, next_query
            
        except Exception as e:
            logger.error(f"判断下一跳失败: {str(e)}", exc_info=True)
            # 如果判断失败，默认不继续检索
            return False, ""
    
    def answer_question(self, question: str, search_type: str = "hybrid", limit: int = 5) -> Dict[str, Any]:
        """回答问题"""
        try:
            logger.info(f"开始回答问题: {question}")
            
            # 搜索相关文档
            if search_type == "semantic":
                documents = self.semantic_search(question, limit)
            elif search_type == "keyword":
                documents = self.keyword_search(question, limit)
            else:
                documents = self.hybrid_search(question, limit)
            
            if not documents:
                return {
                    "answer": "我无法找到相关的信息来回答这个问题。",
                    "sources": [],
                    "search_type": search_type
                }
            
            # 构建上下文
            context = "\n\n".join([doc['content'] for doc in documents])
            
            # 生成答案
            answer = langchain_manager.answer_with_context(question, context)
            
            # 准备来源信息
            sources = []
            for doc in documents:
                metadata = doc.get('metadata', {})
                sources.append({
                    "title": metadata.get('title', '未知'),
                    "filename": metadata.get('filename', '未知'),
                    "resume_id": metadata.get('resume_id', 0),
                    "relevance": 1 - doc.get('distance', 1)  # 转换为相关性分数
                })
            
            result = {
                "answer": answer,
                "sources": sources,
                "search_type": search_type,
                "total_sources": len(sources)
            }
            
            logger.info(f"问题回答完成，使用了 {len(sources)} 个来源")
            return result
            
        except Exception as e:
            logger.error(f"问题回答失败: {str(e)}", exc_info=True)
            return {
                "answer": "抱歉，处理您的问题时出现了错误。",
                "sources": [],
                "search_type": search_type
            }