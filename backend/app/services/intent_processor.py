#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
意图处理器 - 负责查询意图提取、多跳判断、搜索限制等
"""

import logging
import re
import json
from typing import List, Dict, Any, Optional

from app.services.langchain_manager import langchain_manager

logger = logging.getLogger(__name__)


class IntentProcessor:
    """意图处理器"""
    
    def __init__(self):
        logger.info("IntentProcessor初始化完成")
    
    def extract_name_from_title(self, title: str) -> str:
        """从title中提取姓名"""
        if '】' in title:
            name = title.split('】')[1].strip().split(' ')[0].split('一年')[0].strip()
        elif '_' in title:
            name = title.split('_')[-1].strip().split(' ')[0].split('一年')[0].strip()
        else:
            name = '未知'
        return name
    
    def extract_name_from_question(self, question: str) -> Optional[str]:
        """从问题中提取姓名（简单模式匹配）"""
        # 常见的中文姓名模式：2-4个中文字符
        # 匹配"XXX有"、"XXX的"、"XXX是否"等模式
        patterns = [
            r'^([\u4e00-\u9fa5]{2,4})(?:有|的|是否|有没有|是否|有没有)',
            r'([\u4e00-\u9fa5]{2,4})(?:有|的|是否|有没有|是否|有没有)',
            r'^([\u4e00-\u9fa5]{2,4})\s',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, question)
            if match:
                name = match.group(1)
                # 过滤掉常见的非姓名词汇
                if name not in ['这个', '那个', '哪个', '什么', '如何', '怎么', '为什么', '是否', '有没有']:
                    return name
        
        return None
    
    def extract_name_from_chat_history(self, chat_history: List[Dict[str, str]] = None) -> Optional[str]:
        """从对话历史中提取最近提到的姓名"""
        if not chat_history:
            return None
        
        # 从最近的对话中查找姓名（2-4个中文字符）
        # 常见模式："给我XXX的个人信息"、"XXX有"、"XXX的"、"XXX是否"等
        name_patterns = [
            r'给我([\u4e00-\u9fa5]{2,4})的(?:个人信息|简历|联系方式)',
            r'([\u4e00-\u9fa5]{2,4})(?:的|有|个人信息|简历|联系方式)',
            r'([\u4e00-\u9fa5]{2,4})(?:有|是否|有没有)',
        ]
        
        # 从最近的对话中查找（最多查看最近10条消息）
        for msg in reversed(chat_history[-10:]):
            content = msg.get("content", "")
            # 依次尝试每个模式
            for pattern in name_patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    name = match if isinstance(match, str) else match[0] if isinstance(match, tuple) else str(match)
                    # 过滤掉常见的非姓名词汇
                    if name and name not in ['这个', '那个', '哪个', '什么', '如何', '怎么', '为什么', '是否', '有没有', '给我', '个人信息', '简历', '联系方式']:
                        logger.info(f"从对话历史中提取到姓名: {name}")
                        return name
        
        return None
    
    def needs_multi_hop(self, question: str, query_intent: Dict[str, Any] = None) -> bool:
        """判断是否需要多跳检索"""
        try:
            # 如果提供了意图，可以基于意图类型快速判断
            if query_intent:
                query_type = query_intent.get("query_type", "general")
                # specific_person 类型通常是单跳（查询特定人员的属性）
                if query_type == "specific_person":
                    logger.info(f"基于意图判断：specific_person 类型，判断为单跳")
                    return False
                # attribute_filter 和 general 类型需要进一步判断
            
            # 使用LLM判断（原有逻辑）
            llm = langchain_manager.get_chat_model()
            prompt = f"""判断以下问题是否需要多跳检索（需要多次查询才能回答）。

问题：{question}

多跳检索的特征：
1. 需要先找到一个信息，然后基于这个信息再查询另一个信息
2. 例如："有西语证书的人中，谁的年龄最小？" - 需要先找有西语证书的人，再比较年龄
3. 例如："陈某有西语证书吗？" - 这是单跳，直接查询陈某的证书信息

单跳检索的特征：
1. 可以直接通过一次查询回答
2. 例如："给我有西语证书的简历" - 直接搜索证书关键词
3. 例如："陈某的联系方式" - 直接查询陈某的信息

请只回答"是"或"否"，不要其他内容。"""
            response = llm.invoke(prompt)
            answer = response.content.strip().lower()
            result = "是" in answer or "yes" in answer or "true" in answer
            logger.info(f"多跳判断结果: {question} -> {result}")
            return result
        except Exception as e:
            logger.error(f"多跳判断失败: {str(e)}", exc_info=True)
            return False
    
    def determine_search_limit(self, question: str) -> int:
        """根据问题类型动态确定检索数量"""
        try:
            question_lower = question.lower()
            
            # 需要全面检索的问题模式（需要找到所有符合条件的简历）
            comprehensive_search_patterns = [
                "给我有" in question_lower and "的简历" in question_lower,
                "有哪些" in question_lower,
                "有多少" in question_lower,
                "几份" in question_lower or "几个" in question_lower,
                "所有" in question_lower and "简历" in question_lower,
                "全部" in question_lower and "简历" in question_lower,
            ]
            
            if any(comprehensive_search_patterns):
                logger.info(f"检测到全面检索模式，使用较大limit: 20")
                return 20
            
            # 默认使用较小的limit（针对特定人员或特定问题的查询）
            logger.info(f"使用默认limit: 5")
            return 5
            
        except Exception as e:
            logger.error(f"确定检索数量失败: {str(e)}", exc_info=True)
            return 5
    
    def extract_query_intent(self, question: str, chat_history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """使用LLM提取查询意图和结构化条件"""
        try:
            logger.info(f"开始提取查询意图: \"{question}\"")
            
            llm = langchain_manager.get_chat_model()
            
            # 格式化对话历史
            history_text = ""
            if chat_history:
                history_text = "\n\n对话历史：\n"
                for msg in chat_history[-6:]:
                    role_name = "用户" if msg["role"] == "user" else "助手"
                    history_text += f"{role_name}: {msg['content']}\n"
            else:
                history_text = "\n\n对话历史：无"

            prompt = f"""分析以下问题，提取查询意图和过滤条件。

当前问题：{question}
{history_text}

重要提示：
1. 如果问题中包含代词（"他"、"她"、"这个人"、"该人员"等），请从对话历史中推断指代的对象
2. 例如：如果对话历史中提到"陈某"，当前问题问"他有西语证书吗"，则"他"指代"陈某"

任务：
1. 判断查询类型：
- "specific_person": 询问特定人员的信息（如"陈某有西语证书吗"、"他有西语证书吗"）
- "attribute_filter": 根据属性筛选候选人（如"年纪不超过20岁的候选者"、"期望城市是上海的候选者"）
- "general": 一般性查询（如"Python工程师需要什么技能"）

2. 提取过滤条件：
- name: 特定人员姓名列表（如 ["陈某"]）。如果问题中有代词，从对话历史中推断姓名
- age: 年龄条件，格式 {{"operator": "<=", "value": 20}}
- city: 期望城市列表（如 ["上海", "北京"]）
- salary_min: 最低薪资（数字）
- salary_max: 最高薪资（数字）
- skills: 技能要求列表（如 ["Python", "Java"]）
- certificates: 证书要求列表（如 ["西语证书", "英语四级"]）
- education: 学历要求（如 "本科", "硕士"）
- experience_years: 工作经验年限，格式 {{"operator": ">=", "value": 3}}

3. 提取需要返回的属性（如果问题询问特定信息）

请以JSON格式回答，只返回JSON，不要其他内容。"""
            
            response = llm.invoke(prompt)
            answer = response.content.strip()
            
            # 解析JSON
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', answer, re.DOTALL)
            if json_match:
                intent = json.loads(json_match.group())
                logger.info(f"查询意图提取完成: query_type={intent.get('query_type')}, filters={intent.get('filters', {})}")
                return intent
            else:
                logger.warning(f"LLM返回格式不正确，尝试直接解析: {answer}")
                try:
                    intent = json.loads(answer)
                    return intent
                except:
                    logger.warning(f"无法解析JSON，返回默认值")
                    return {"query_type": "general", "filters": {}, "attributes": []}
                    
        except Exception as e:
            logger.error(f"提取查询意图失败: {str(e)}", exc_info=True)
            return {"query_type": "general", "filters": {}, "attributes": []}

