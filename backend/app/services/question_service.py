#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
问题生成和评估服务
"""

import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.services.langchain_manager import langchain_manager

# 配置日志
logger = logging.getLogger(__name__)

class QuestionService:
    """问题生成和评估服务"""
    
    def __init__(self):
        pass
    
    def generate_questions(self, context: str, num: int = 3) -> List[Dict[str, Any]]:
        """生成问题"""
        return langchain_manager.generate_questions(context, num)
    
    def evaluate_question(self, question: str, answer: str) -> Dict[str, Any]:
        """评估问题"""
        return langchain_manager.evaluate_question(question, answer)
    
    def answer_with_context(self, question: str, context: str) -> str:
        """基于上下文回答问题"""
        return langchain_manager.answer_with_context(question, context)