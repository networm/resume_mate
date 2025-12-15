#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI信息提取服务
"""

import json
import re
from typing import Dict, Optional
from app.core.config import settings
from app.services.langchain_manager import langchain_manager

class AIExtractor:
    """AI信息提取器"""
    
    def __init__(self):
        pass
        
    def extract_resume_info(self, content: str) -> Dict[str, Optional[str]]:
        """提取简历信息"""
        return langchain_manager.extract_resume_info(content)