#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档处理器 - 负责文档过滤、格式化、去重和内容提取
"""

import logging
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.services.rag_service import RAGService
from app.services.intent_processor import IntentProcessor

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self, rag_service: RAGService = None, intent_processor: IntentProcessor = None):
        self.rag_service = rag_service or RAGService()
        self.intent_processor = intent_processor or IntentProcessor()
        logger.info("DocumentProcessor初始化完成")
    
    def expand_certificate_synonyms(self, cert_name: str) -> List[str]:
        """展开证书同义词"""
        cert_lower = cert_name.lower()
        keyword_expansions = self.rag_service.keyword_expansions
        
        # 优先精确匹配
        if cert_lower in keyword_expansions:
            synonyms = keyword_expansions[cert_lower]
            return [cert_name] + synonyms
        
        # 如果没有精确匹配，尝试部分匹配（选择最长的匹配键）
        best_match = None
        best_match_length = 0
        
        for key, synonyms in keyword_expansions.items():
            key_lower = key.lower()
            if cert_lower in key_lower or key_lower in cert_lower:
                if len(key) > best_match_length:
                    best_match = synonyms
                    best_match_length = len(key)
        
        if best_match:
            return [cert_name] + best_match
        
        return [cert_name]
    
    def deduplicate_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重文档：根据姓名和内容相似度去除重复简历"""
        seen_resumes = {}
        deduplicated = []
        removed_count = 0
        
        for doc in documents:
            metadata = doc.get('metadata', {})
            resume_id = metadata.get('resume_id', '未知')
            title = metadata.get('title', '未知')
            content = doc.get('content', '')
            name = self.intent_processor.extract_name_from_title(title)
            
            if name == '未知':
                deduplicated.append(doc)
                continue
            
            content_preview = content[:500].strip()
            
            if name in seen_resumes:
                existing_resume_id, existing_content = seen_resumes[name]
                
                if resume_id == existing_resume_id:
                    deduplicated.append(doc)
                    continue
                
                similarity = self.calculate_content_similarity(content_preview, existing_content)
                
                if similarity > 0.9:
                    removed_count += 1
                    logger.debug(f"检测到重复简历: 姓名={name}, 已存在resume_id={existing_resume_id}, 重复resume_id={resume_id}, 相似度={similarity:.2%}")
                    continue
            
            seen_resumes[name] = (resume_id, content_preview)
            deduplicated.append(doc)
        
        if removed_count > 0:
            logger.info(f"去重完成: 移除了 {removed_count} 个重复简历片段，保留 {len(deduplicated)} 个唯一片段")
        
        return deduplicated
    
    def calculate_content_similarity(self, content1: str, content2: str) -> float:
        """计算两个内容的相似度（简单的字符重叠率）

        参数:
        content1: 内容1
        content2: 内容2

        返回:
        相似度（0-1之间）
        """
        if not content1 or not content2:
            return 0.0
        
        # 使用简单的集合交集方法计算相似度
        # 将内容转换为字符集合（去除空格和标点）
        chars1 = set(re.sub(r'[\s\W]', '', content1.lower()))
        chars2 = set(re.sub(r'[\s\W]', '', content2.lower()))
        
        if not chars1 or not chars2:
            return 0.0
        
        # 计算Jaccard相似度
        intersection = len(chars1 & chars2)
        union = len(chars1 | chars2)
        
        if union == 0:
            return 0.0
        
        similarity = intersection / union
        
        # 如果内容长度差异很大，降低相似度
        len_ratio = min(len(content1), len(content2)) / max(len(content1), len(content2))
        similarity = similarity * len_ratio
        
        return similarity
    
    def filter_and_format_documents(
        self,
        documents: List[Dict[str, Any]],
        question: str,
        query_intent: Dict[str, Any] = None,
        chat_history: List[Dict[str, str]] = None
    ) -> tuple[str, List[Dict[str, Any]], Dict[str, Any]]:
        """
        基于查询意图智能过滤文档并格式化上下文

        参数:
        documents: 检索到的文档列表
        question: 当前问题
        query_intent: 查询意图（如果为None，会自动提取）
        chat_history: 对话历史，用于理解代词指代

        返回: (context, filtered_documents, filter_info)
        filter_info包含：
        - has_person_resume: 是否找到了指定人员的简历（即使被过滤掉）
        - filter_reasons: 过滤原因统计
        """
        # 方案C：去重逻辑 - 根据姓名和内容相似度去除重复简历
        documents = self.deduplicate_documents(documents)
        logger.info(f"去重后剩余 {len(documents)} 个文档片段")

        # 如果没有提供意图，先提取（使用对话历史）
        if query_intent is None:
            query_intent = self.intent_processor.extract_query_intent(question, chat_history)
        
        filters = query_intent.get("filters", {})
        query_type = query_intent.get("query_type", "general")

        logger.info(f"开始智能过滤文档: query_type={query_type}, filters={filters}")

        # 构建上下文，为每个文档片段添加明确的简历标识
        context_parts = []
        filtered_documents = []
        filtered_count = 0
        filter_reasons = {}  # 记录过滤原因，用于调试
        has_person_resume = False  # 是否找到了指定人员的简历

        # 检查是否找到了指定人员的简历（即使被其他条件过滤掉）
        if filters.get("name"):
            target_names = filters["name"]
            for doc in documents:
                metadata = doc.get('metadata', {})
                title = metadata.get('title', '未知')
                name = self.intent_processor.extract_name_from_title(title)
                if name in target_names:
                    has_person_resume = True
                    break
        
        for i, doc in enumerate(documents):
            metadata = doc.get('metadata', {})
            resume_id = metadata.get('resume_id', '未知')
            title = metadata.get('title', '未知')
            content = doc.get('content', '')
            
            # 从title中提取姓名
            name = self.intent_processor.extract_name_from_title(title)
            
            # 应用各种过滤条件
            should_include = True
            filter_reason = None

            # 1. 姓名过滤
            if filters.get("name"):
                if name not in filters["name"]:
                    should_include = False
                    filter_reason = f"姓名不匹配: {name} not in {filters['name']}"
        
            # 2. 年龄过滤
            if should_include and filters.get("age"):
                age = self.extract_age_from_content(content)
                if age is not None:
                    if not self.check_age_condition(age, filters["age"]):
                        should_include = False
                        filter_reason = f"年龄不满足: {age} {filters['age']}"
                else:
                    logger.debug(f"无法从简历中提取年龄: resume_id={resume_id}")
        
            # 3. 城市过滤
            if should_include and filters.get("city"):
                cities = self.extract_cities_from_content(content)
                if cities:
                    if not any(city in cities for city in filters["city"]):
                        should_include = False
                        filter_reason = f"城市不匹配: {cities} not contains {filters['city']}"
                else:
                    logger.debug(f"无法从简历中提取城市: resume_id={resume_id}")

            # 4. 技能过滤
            if should_include and filters.get("skills"):
                skills = self.extract_skills_from_content(content)
                content_lower = content.lower()
                required_skills = [s.lower() for s in filters["skills"]]
                if not any(skill in content_lower for skill in required_skills):
                    should_include = False
                    filter_reason = f"技能不匹配: 需要 {filters['skills']}"
        
            # 5. 证书过滤（使用同义词匹配）
            if should_include and filters.get("certificates"):
                certificates = self.extract_certificates_from_content(content)
                content_lower = content.lower()
                required_certs = filters["certificates"]  # 保持原始大小写，用于同义词展开
                
                cert_matched = False
                matched_synonym = None
                
                for cert in required_certs:
                    # 展开证书同义词
                    cert_synonyms = self.expand_certificate_synonyms(cert)
                    cert_synonyms_lower = [s.lower() for s in cert_synonyms]
                    
                    # 方法1：检查提取的证书列表（使用同义词）
                    for extracted_cert in certificates:
                        extracted_cert_lower = extracted_cert.lower()
                        for synonym in cert_synonyms_lower:
                            if synonym in extracted_cert_lower or extracted_cert_lower in synonym:
                                cert_matched = True
                                matched_synonym = synonym
                                logger.debug(f"证书匹配成功（提取列表）: {cert} -> {extracted_cert} (同义词: {synonym})")
                                break
                        if cert_matched:
                            break
                    
                    if cert_matched:
                        break
                    
                    # 方法2：在内容中直接搜索（使用同义词）
                    for synonym in cert_synonyms_lower:
                        if synonym in content_lower:
                            cert_matched = True
                            matched_synonym = synonym
                            logger.debug(f"证书匹配成功（内容搜索）: {cert} -> 找到同义词 {synonym}")
                            break
                    
                    if cert_matched:
                        break

                if not cert_matched:
                    should_include = False
                    filter_reason = f"证书不匹配: 需要 {filters['certificates']}，未找到匹配的同义词"
                    logger.debug(f"证书匹配失败: 查询证书={filters['certificates']}, 提取的证书={certificates}, resume_id={resume_id}")
        
            # 6. 薪资过滤
            if should_include and (filters.get("salary_min") or filters.get("salary_max")):
                salary = self.extract_salary_from_content(content)
                if salary:
                    if filters.get("salary_min") and salary < filters["salary_min"]:
                        should_include = False
                        filter_reason = f"薪资过低: {salary} < {filters['salary_min']}"
                    if should_include and filters.get("salary_max") and salary > filters["salary_max"]:
                        should_include = False
                        filter_reason = f"薪资过高: {salary} > {filters['salary_max']}"
                else:
                    logger.debug(f"无法从简历中提取薪资: resume_id={resume_id}")
        
            if not should_include:
                filtered_count += 1
                if filter_reason:
                    filter_reasons[resume_id] = filter_reason
                logger.debug(f"过滤掉片段: resume_id={resume_id}, 姓名={name}, 原因={filter_reason}")
                continue

            # 为每个片段添加明确的标识
            context_part = f"[简历片段 {i+1} - 简历ID: {resume_id}, 姓名: {name}, 标题: {title}]\n{content}"
            context_parts.append(context_part)
            filtered_documents.append(doc)
        
        if filtered_count > 0:
            logger.info(f"根据查询条件过滤，共过滤掉 {filtered_count} 个不匹配的片段，剩余 {len(context_parts)} 个片段")
            if filter_reasons:
                logger.debug(f"过滤原因统计: {filter_reasons}")
        
        context = "\n\n".join(context_parts)
        filter_info = {
            "has_person_resume": has_person_resume,
            "filter_reasons": filter_reasons,
            "filtered_count": filtered_count
        }
        return context, filtered_documents, filter_info

    def extract_age_from_content(self, content: str) -> Optional[int]:
        """从简历内容中提取年龄"""
        # 匹配年龄模式：XX岁、年龄XX、XX周岁等
        patterns = [
            r'(\d{1,2})岁',
            r'年龄[：:]\s*(\d{1,2})',
            r'(\d{1,2})周岁',
            r'(\d{4})年出生',  # 出生年份，需要计算年龄
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                value = int(match.group(1))
                # 如果是出生年份，计算年龄（假设当前是2024年）
                if '年出生' in match.group(0):
                    current_year = datetime.now().year
                    age = current_year - value
                    if 18 <= age <= 100:  # 合理的年龄范围
                        return age
                elif 18 <= value <= 100:  # 合理的年龄范围
                    return value
        
        return None

    def extract_cities_from_content(self, content: str) -> List[str]:
        """从简历内容中提取期望城市"""
        cities = []
        # 常见城市列表
        common_cities = ['北京', '上海', '广州', '深圳', '杭州', '南京', '成都', '武汉', '西安', '苏州',
                        '天津', '重庆', '长沙', '郑州', '济南', '青岛', '大连', '厦门', '福州', '合肥']

        # 匹配期望城市相关关键词
        city_patterns = [
            r'期望城市[：:]\s*([^，。\n]+)',
            r'工作地点[：:]\s*([^，。\n]+)',
            r'期望地点[：:]\s*([^，。\n]+)',
        ]
        
        for pattern in city_patterns:
            match = re.search(pattern, content)
            if match:
                city_text = match.group(1)
                # 检查是否包含常见城市
                for city in common_cities:
                    if city in city_text:
                        cities.append(city)
        
        return cities

    def extract_salary_from_content(self, content: str) -> Optional[int]:
        """从简历内容中提取期望薪资"""
        # 匹配薪资模式：XXK、XX-XXK、XX万等
        patterns = [
            r'(\d+)[-~](\d+)K',
            r'(\d+)[-~](\d+)k',
            r'(\d+)[-~](\d+)万',
            r'期望薪资[：:]\s*(\d+)',
            r'薪资要求[：:]\s*(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                if len(match.groups()) == 2:
                    # 范围薪资，取平均值
                    min_salary = int(match.group(1))
                    max_salary = int(match.group(2))
                    if '万' in match.group(0):
                        return (min_salary + max_salary) * 5000  # 转换为月薪（万元*10/2）
                    else:
                        return (min_salary + max_salary) * 500  # K转换为数字
                else:
                    value = int(match.group(1))
                    if '万' in match.group(0):
                        return value * 10000  # 万元转换为数字
                    elif 'K' in match.group(0) or 'k' in match.group(0):
                        return value * 1000  # K转换为数字
                    else:
                        return value

        return None

    def extract_skills_from_content(self, content: str) -> List[str]:
        """从简历内容中提取技能"""
        skills = []
        # 匹配技能相关关键词
        skill_patterns = [
            r'技能[：:]\s*([^，。\n]+)',
            r'专业技能[：:]\s*([^，。\n]+)',
            r'技术栈[：:]\s*([^，。\n]+)',
        ]
        
        for pattern in skill_patterns:
            match = re.search(pattern, content)
            if match:
                skill_text = match.group(1)
                # 分割技能（按逗号、分号等）
                skill_list = re.split(r'[，,、;；]', skill_text)
                skills.extend([s.strip() for s in skill_list if s.strip()])
        
        return skills

    def extract_certificates_from_content(self, content: str) -> List[str]:
        """从简历内容中提取证书"""
        certificates = []
        # 匹配证书相关关键词
        cert_keywords = [
            '证书', '资格证书', 'CET', '英语', '西语', '西班牙语',
            '专业四级', '专业八级', 'DELE', 'EEE-4'
        ]

        # 查找包含证书关键词的句子
        cert_pattern = r'[^。，,，]*?(?:证书|CET|英语|西语|西班牙语|专业四级|专业八级|DELE|EEE-4)[^。，,，]*?'
        matches = re.findall(cert_pattern, content)

        for match in matches:
            cert_text = match.strip()
            if cert_text:
                certificates.append(cert_text)
        
        return certificates

    def check_age_condition(self, age: int, condition: Dict[str, Any]) -> bool:
        """检查年龄是否满足条件"""
        operator = condition.get("operator", "==")
        value = condition.get("value", 0)
        
        if operator == "<=":
            return age <= value
        elif operator == ">=":
            return age >= value
        elif operator == "<":
            return age < value
        elif operator == ">":
            return age > value
        elif operator == "==":
            return age == value
        else:
            return True  # 未知操作符，默认通过

