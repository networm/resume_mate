#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识库服务
"""

import asyncio
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
import chromadb
from chromadb.config import Settings

from langchain_core.documents import Document

from app.core.config import settings
from app.models.resume import Resume
from app.services.langchain_manager import langchain_manager

# 配置日志
logger = logging.getLogger(__name__)

class KnowledgeService:
    """知识库服务"""
    
    def __init__(self):
        try:
            logger.info("开始初始化KnowledgeService")
            
            # 初始化ChromaDB
            logger.info(f"初始化ChromaDB，路径: {settings.CHROMA_PERSIST_DIRECTORY}")
            self.chroma_client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIRECTORY,
                settings=Settings(anonymized_telemetry=False)
            )
            logger.info("ChromaDB客户端初始化成功")
            
            # 获取或创建集合
            self.collection = self.chroma_client.get_or_create_collection(
                name="resume_knowledge_base",
                metadata={"description": "简历知识库"}
            )
            logger.info("ChromaDB集合获取/创建成功")
            logger.info("KnowledgeService初始化完成")
            
        except Exception as e:
            logger.error(f"KnowledgeService初始化失败: {str(e)}", exc_info=True)
            raise
    
    async def index_resume(self, resume_id: int, db: Session) -> bool:
        """为简历建立向量索引"""
        try:
            # 获取简历信息
            resume = db.query(Resume).filter(Resume.id == resume_id).first()
            if not resume or not resume.content:
                return False
            
            # 删除已存在的索引
            await self.remove_resume_index(resume_id)
            
            # 分割文本
            text_splitter = langchain_manager.get_text_splitter()
            documents = text_splitter.create_documents([resume.content])
            
            # 准备数据
            texts = [doc.page_content for doc in documents]
            metadatas = [{
                "resume_id": resume_id,
                "title": resume.title,
                "filename": resume.filename,
                "chunk_id": i
            } for i in range(len(texts))]
            ids = [f"resume_{resume_id}_chunk_{i}" for i in range(len(texts))]
            
            # 生成嵌入向量
            embeddings_model = langchain_manager.get_embeddings()
            embeddings = embeddings_model.embed_documents(texts)
            
            # 添加到ChromaDB
            self.collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            # 更新数据库状态
            resume.is_indexed = True
            db.commit()
            
            return True
            
        except Exception as e:
            print(f"建立简历索引失败: {e}")
            return False
    
    async def index_all_resumes(self, db: Session) -> int:
        """为所有简历建立向量索引"""
        count = 0
        resumes = db.query(Resume).filter(
            Resume.processing_status == 'completed',
            Resume.is_indexed == False
        ).all()
        
        for resume in resumes:
            if await self.index_resume(resume.id, db):
                count += 1
        
        return count
    
    async def index_all_resumes_async(self, db: Session):
        """异步为所有简历建立向量索引（后台任务）"""
        try:
            print("开始批量建立索引任务...")
            count = 0
            resumes = db.query(Resume).filter(
                Resume.processing_status == 'completed',
                Resume.is_indexed == False
            ).all()
            
            print(f"找到 {len(resumes)} 个需要建立索引的简历")
            
            for resume in resumes:
                try:
                    if await self.index_resume(resume.id, db):
                        count += 1
                        print(f"简历 {resume.id} 索引建立成功 ({count}/{len(resumes)})")
                    else:
                        print(f"简历 {resume.id} 索引建立失败")
                except Exception as e:
                    print(f"简历 {resume.id} 索引建立出错: {str(e)}")
                    continue
            
            print(f"批量建立索引任务完成，成功处理 {count} 个简历")
            
        except Exception as e:
            print(f"批量建立索引任务失败: {str(e)}")
    
    async def remove_resume_index(self, resume_id: int) -> bool:
        """删除简历的向量索引"""
        try:
            # 查找并删除相关文档
            results = self.collection.get(
                where={"resume_id": resume_id}
            )
            
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                return True
            
            return False
            
        except Exception as e:
            print(f"删除简历索引失败: {e}")
            return False
    
    async def get_stats(self, db: Session) -> Dict[str, Any]:
        """获取知识库统计信息"""
        try:
            logger.info("开始获取知识库统计信息")
            
            # 数据库统计
            logger.info("查询数据库统计信息")
            total_resumes = db.query(Resume).count()
            processed_resumes = db.query(Resume).filter(Resume.processing_status == 'completed').count()
            indexed_resumes = db.query(Resume).filter(Resume.is_indexed == True).count()
            logger.info(f"数据库统计: 总数={total_resumes}, 已处理={processed_resumes}, 已索引={indexed_resumes}")
            
            # 向量数据库统计
            logger.info("查询向量数据库统计信息")
            collection_count = self.collection.count()
            logger.info(f"向量数据库文档数: {collection_count}")
            
            stats = {
                "total_resumes": total_resumes,
                "processed_resumes": processed_resumes,
                "indexed_resumes": indexed_resumes,
                "vector_documents": collection_count,
                "processing_rate": processed_resumes / total_resumes if total_resumes > 0 else 0,
                "indexing_rate": indexed_resumes / total_resumes if total_resumes > 0 else 0
            }
            
            logger.info(f"统计信息计算完成: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"获取统计信息失败: {str(e)}", exc_info=True)
            return {}