#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索服务
"""

import asyncio
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import chromadb

from langchain_openai import OpenAIEmbeddings,ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from app.core.config import settings
from app.models.resume import Resume
from app.models.schemas import SearchResult

class SearchService:
    """搜索服务"""
    
    def __init__(self):
        # 初始化嵌入模型
        self.embeddings = OpenAIEmbeddings(
            model="Qwen/Qwen3-Embedding-8B",
            api_key=settings.SILICONFLOW_API_KEY,
            base_url=settings.SILICONFLOW_BASE_URL
        )
        
        # 初始化聊天模型
        self.llm = ChatOpenAI(
            model="Qwen/Qwen3-8B",
            api_key=settings.SILICONFLOW_API_KEY,
            base_url=settings.SILICONFLOW_BASE_URL,
            temperature=0.1
        )
        
        # 初始化ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIRECTORY,
            settings=chromadb.config.Settings(anonymized_telemetry=False)
        )
        
        self.collection = self.chroma_client.get_collection("resume_knowledge_base")
        
        # 搜索提示模板
        self.search_prompt = ChatPromptTemplate.from_template("""
你是一个专业的简历搜索助手。请根据用户查询和检索到的简历内容，生成相关的搜索结果摘要。

用户查询：{query}

检索到的内容：
{context}

请生成一个简洁的摘要，说明这些简历内容如何与用户查询相关。
""")
    
    async def semantic_search(
        self, 
        query: str, 
        limit: int = 10, 
        filters: Optional[Dict] = None,
        db: Session = None
    ) -> List[SearchResult]:
        """语义搜索"""
        try:
            # 生成查询向量
            query_embedding = self.embeddings.embed_query(query)
            
            # 构建搜索条件
            where_clause = {}
            if filters:
                where_clause.update(filters)
            
            # 执行向量搜索
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_clause if where_clause else None
            )
            
            # 处理搜索结果
            search_results = []
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0],
                    results['metadatas'][0],
                    results['distances'][0]
                )):
                    # 计算相似度分数（距离越小，相似度越高）
                    score = 1 - distance
                    
                    search_results.append(SearchResult(
                        resume_id=metadata['resume_id'],
                        title=metadata['title'],
                        content=doc,
                        score=score,
                        metadata=metadata
                    ))
            
            return search_results
            
        except Exception as e:
            print(f"语义搜索失败: {e}")
            return []
    
    async def keyword_search(
        self, 
        query: str, 
        limit: int = 10, 
        filters: Optional[Dict] = None,
        db: Session = None
    ) -> List[SearchResult]:
        """关键词搜索"""
        try:
            # 构建搜索条件
            where_clause = {}
            if filters:
                where_clause.update(filters)
            
            # 执行关键词搜索
            results = self.collection.query(
                query_texts=[query],
                n_results=limit,
                where=where_clause if where_clause else None
            )
            
            # 处理搜索结果
            search_results = []
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0],
                    results['metadatas'][0],
                    results['distances'][0]
                )):
                    # 计算相似度分数
                    score = 1 - distance
                    
                    search_results.append(SearchResult(
                        resume_id=metadata['resume_id'],
                        title=metadata['title'],
                        content=doc,
                        score=score,
                        metadata=metadata
                    ))
            
            return search_results
            
        except Exception as e:
            print(f"关键词搜索失败: {e}")
            return []
    
    async def hybrid_search(
        self, 
        query: str, 
        limit: int = 10, 
        filters: Optional[Dict] = None,
        db: Session = None
    ) -> List[SearchResult]:
        """混合搜索（语义+关键词）"""
        try:
            # 并行执行语义搜索和关键词搜索
            semantic_task = self.semantic_search(query, limit, filters, db)
            keyword_task = self.keyword_search(query, limit, filters, db)
            
            semantic_results, keyword_results = await asyncio.gather(
                semantic_task, keyword_task
            )
            
            # 合并和去重结果
            combined_results = {}
            
            # 添加语义搜索结果
            for result in semantic_results:
                key = result.resume_id
                if key not in combined_results or result.score > combined_results[key].score:
                    combined_results[key] = result
            
            # 添加关键词搜索结果
            for result in keyword_results:
                key = result.resume_id
                if key not in combined_results or result.score > combined_results[key].score:
                    combined_results[key] = result
            
            # 按分数排序并限制结果数量
            final_results = sorted(
                combined_results.values(),
                key=lambda x: x.score,
                reverse=True
            )[:limit]
            
            return final_results
            
        except Exception as e:
            print(f"混合搜索失败: {e}")
            return []
    
    async def get_suggestions(self, query: str, limit: int = 5, db: Session = None) -> List[str]:
        """获取搜索建议"""
        try:
            # 简单的建议生成：基于查询词生成相关建议
            suggestions = []
            
            # 添加查询词本身
            suggestions.append(query)
            
            # 基于查询词生成相关建议
            if "python" in query.lower():
                suggestions.extend(["Python开发", "Python工程师", "Python技能"])
            if "java" in query.lower():
                suggestions.extend(["Java开发", "Java工程师", "Java技能"])
            if "前端" in query.lower() or "frontend" in query.lower():
                suggestions.extend(["前端开发", "React", "Vue", "JavaScript"])
            if "后端" in query.lower() or "backend" in query.lower():
                suggestions.extend(["后端开发", "API开发", "数据库"])
            
            return suggestions[:limit]
            
        except Exception as e:
            print(f"获取搜索建议失败: {e}")
            return []