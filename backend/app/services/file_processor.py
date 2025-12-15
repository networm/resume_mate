#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件处理服务
"""

import os
import asyncio
from pathlib import Path
from typing import Optional
import docx
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.resume import Resume
from app.services.resume_service import ResumeService
from app.services.ai_extractor import AIExtractor
from app.core.logger import get_api_logger
from app.utils.pdf import pdf_processor, extract_pdf_text, process_pdf_with_ocr

class FileProcessor:
    """文件处理器"""
    
    def __init__(self):
        self.ai_extractor = AIExtractor()
        self.logger = get_api_logger()
    
    async def process_resume_async(self, resume_id: int, file_path: str):
        """异步处理简历文件"""
        self.logger.info(f"开始后台处理简历文件 - ID: {resume_id}, 路径: {file_path}")
        # 设置状态为处理中
        self._update_resume_status(resume_id, 'processing')
        try:
            # 在线程池中执行CPU密集型任务
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._process_resume, resume_id, file_path)
            self.logger.info(f"简历文件处理完成 - ID: {resume_id}")
        except Exception as e:
            self.logger.error(f"简历文件处理失败 - ID: {resume_id}, 错误: {str(e)}")
            # 更新简历状态为处理失败
            self._update_resume_status(resume_id, 'failed')
    
    def _process_resume(self, resume_id: int, file_path: str):
        """处理简历文件"""
        db = SessionLocal()
        try:
            resume_service = ResumeService(db)
            resume = db.query(Resume).filter(Resume.id == resume_id).first()
            
            if not resume:
                return
            
            # 提取文本内容
            content = self._extract_text(file_path)
            if not content:
                self.logger.error(f"提取文本内容失败 - ID: {resume_id}")
                return
            
            self.logger.info(f"提取文本内容成功 - ID: {resume_id} 内容: {content}")
            # 更新简历内容
            resume.content = content
            resume.summary = self._generate_summary(content)
            self.logger.info(f"更新简历内容成功 - ID: {resume_id} 摘要: {resume.summary}")

            # 使用AI提取关键信息
            extracted_info = self.ai_extractor.extract_resume_info(content)
            if not extracted_info:
                self.logger.error(f"提取关键信息失败 - ID: {resume_id}")
                return
            
            self.logger.info(f"提取关键信息成功 - ID: {resume_id} 姓名: {extracted_info.get('name')} 邮箱: {extracted_info.get('email')} 电话: {extracted_info.get('phone')} 教育经历: {extracted_info.get('education')} 工作经验: {extracted_info.get('experience')} 技能: {extracted_info.get('skills')}")
            
            if extracted_info:
                # 确保所有字段都是字符串类型，避免SQLite类型错误
                resume.name = str(extracted_info.get('name', '')) if extracted_info.get('name') else None
                resume.email = str(extracted_info.get('email', '')) if extracted_info.get('email') else None
                resume.phone = str(extracted_info.get('phone', '')) if extracted_info.get('phone') else None
                resume.education = str(extracted_info.get('education', '')) if extracted_info.get('education') else None
                resume.experience = str(extracted_info.get('experience', '')) if extracted_info.get('experience') else None
                resume.skills = str(extracted_info.get('skills', '')) if extracted_info.get('skills') else None

            # 标记为已处理
            resume.processing_status = 'completed'
            
            db.commit()
            self.logger.info(f"更新简历状态成功 - ID: {resume_id} 状态: {resume.processing_status}")
            
        except Exception as e:
            print(f"处理简历文件时出错: {e}")
            db.rollback()
        finally:
            db.close()
    
    def _extract_text(self, file_path: str) -> Optional[str]:
        """提取文件文本内容"""
        try:
            file_ext = Path(file_path).suffix.lower()
            
            if file_ext == '.pdf':
                return self._extract_pdf_text(file_path)
            elif file_ext in ['.doc', '.docx']:
                return self._extract_docx_text(file_path)
            elif file_ext == '.txt':
                return self._extract_txt_text(file_path)
            else:
                return None
                
        except Exception as e:
            print(f"提取文本内容时出错: {e}")
            return None
    
    def _extract_pdf_text(self, file_path: str) -> str:
        """提取PDF文本（增强版，支持图片OCR）"""
        try:
            # 首先尝试使用新的PDF处理工具
            self.logger.info(f"使用增强PDF处理工具提取文本: {file_path}")
            
            # 获取PDF基本信息
            pdf_info = pdf_processor.get_pdf_info(file_path)
            self.logger.info(f"PDF信息: {pdf_info['page_count']}页, {pdf_info['file_size']}字节")
            
            # 智能选择处理策略
            processing_strategy = self._determine_pdf_processing_strategy(file_path, pdf_info)
            
            if processing_strategy == "ocr_required":
                # 包含图片，需要OCR处理
                self.logger.info(f"PDF包含图片，启用OCR处理")
                full_text, images_info = process_pdf_with_ocr(file_path)
                
                # 记录OCR结果
                ocr_count = sum(1 for img in images_info if img.get('ocr_text'))
                if ocr_count > 0:
                    self.logger.info(f"成功识别 {ocr_count} 个图片的文字内容")
                
                return full_text
            else:
                # 纯文本PDF，使用高效提取
                self.logger.info("PDF为纯文本类型，使用高效提取")
                return extract_pdf_text(file_path)
                
        except Exception as e:
            self.logger.error(f"PDF处理失败: {e}")
            raise
    
    def _determine_pdf_processing_strategy(self, file_path: str, pdf_info: dict) -> str:
        """
        智能判断PDF处理策略
        
        Args:
            file_path: PDF文件路径
            pdf_info: PDF基本信息
            
        Returns:
            "text_only": 纯文本PDF
            "ocr_required": 需要OCR处理
        """
        try:
            # 快速检查是否包含图片（不保存图片，只检查）
            images = pdf_processor.extract_images(file_path, output_dir=None)
            
            if not images:
                return "text_only"
            
            # 分析图片特征
            large_images = [img for img in images if img['file_size'] > 50000]  # 大于50KB的图片
            total_image_size = sum(img['file_size'] for img in images)
            
            # 如果图片总大小超过文件大小的30%，可能是扫描版PDF
            if total_image_size > pdf_info['file_size'] * 0.3:
                self.logger.info("检测到扫描版PDF，需要OCR处理")
                return "ocr_required"
            
            # 如果有大图片，可能需要OCR
            if large_images:
                self.logger.info(f"检测到 {len(large_images)} 个大图片，启用OCR处理")
                return "ocr_required"
            
            # 小图片可能是装饰性图片，不需要OCR
            self.logger.info("检测到小图片，可能是装饰性图片，使用纯文本提取")
            return "text_only"
            
        except Exception as e:
            self.logger.warning(f"PDF策略判断失败，默认使用纯文本提取: {e}")
            return "text_only"
    
    def _extract_docx_text(self, file_path: str) -> str:
        """提取DOCX文本"""
        doc = docx.Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    
    def _extract_txt_text(self, file_path: str) -> str:
        """提取TXT文本"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read().strip()
    
    def _generate_summary(self, content: str, max_length: int = 200) -> str:
        """生成简历摘要"""
        if len(content) <= max_length:
            return content
        
        # 简单的摘要生成：取前200个字符
        summary = content[:max_length]
        if summary[-1] not in ['。', '！', '？', '.', '!', '?']:
            summary += "..."
        
        return summary
    
    def _update_resume_status(self, resume_id: int, status: str):
        """更新简历处理状态"""
        db = SessionLocal()
        try:
            resume = db.query(Resume).filter(Resume.id == resume_id).first()
            if resume:
                resume.processing_status = status
                db.commit()
                self.logger.info(f"简历状态已更新 - ID: {resume_id}, 状态: {status}")
        except Exception as e:
            self.logger.error(f"更新简历状态失败 - ID: {resume_id}, 错误: {str(e)}")
            db.rollback()
        finally:
            db.close()