#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LangChain统一管理器
"""

import logging
from typing import Dict, Any, List
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from app.core.config import settings

# 配置日志
logger = logging.getLogger(__name__)

class LangChainManager:
    """LangChain统一管理器"""
    
    def __init__(self):
        self._embeddings = None
        self._chat_models = {}
        self._text_splitter = None
        self._prompts = {}
        
    def get_embeddings(self) -> OpenAIEmbeddings:
        """获取嵌入模型实例"""
        if self._embeddings is None:
            try:
                logger.info("初始化嵌入模型")
                logger.info(f"使用API Key: {settings.SILICONFLOW_API_KEY[:10]}...")
                logger.info(f"使用Base URL: {settings.SILICONFLOW_BASE_URL}")
                
                self._embeddings = OpenAIEmbeddings(
                    model="Qwen/Qwen3-Embedding-8B",
                    api_key=settings.SILICONFLOW_API_KEY,
                    base_url=settings.SILICONFLOW_BASE_URL
                )
                logger.info("嵌入模型初始化成功")
            except Exception as e:
                logger.error(f"嵌入模型初始化失败: {str(e)}", exc_info=True)
                raise
        return self._embeddings
    
    def get_chat_model(self, model_name: str = "Qwen/Qwen3-8B", **kwargs) -> ChatOpenAI:
        """获取聊天模型实例"""
        cache_key = f"{model_name}_{hash(str(kwargs))}"
        
        if cache_key not in self._chat_models:
            try:
                logger.info(f"初始化聊天模型: {model_name}")
                default_kwargs = {
                    "api_key": settings.SILICONFLOW_API_KEY,
                    "base_url": settings.SILICONFLOW_BASE_URL,
                    "temperature": 0.1
                }
                default_kwargs.update(kwargs)
                
                self._chat_models[cache_key] = ChatOpenAI(
                    model=model_name,
                    **default_kwargs
                )
                logger.info(f"聊天模型 {model_name} 初始化成功")
            except Exception as e:
                logger.error(f"聊天模型 {model_name} 初始化失败: {str(e)}", exc_info=True)
                raise
        
        return self._chat_models[cache_key]
    
    def get_text_splitter(self, chunk_size: int = 1000, chunk_overlap: int = 200) -> RecursiveCharacterTextSplitter:
        """获取文本分割器实例"""
        if self._text_splitter is None:
            try:
                logger.info("初始化文本分割器")
                self._text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    length_function=len,
                )
                logger.info("文本分割器初始化成功")
            except Exception as e:
                logger.error(f"文本分割器初始化失败: {str(e)}", exc_info=True)
                raise
        return self._text_splitter
    
    def get_resume_extraction_prompt(self) -> ChatPromptTemplate:
        """获取简历信息提取提示模板"""
        if "resume_extraction" not in self._prompts:
            try:
                logger.info("创建简历信息提取提示模板")
                self._prompts["resume_extraction"] = ChatPromptTemplate.from_template("""
你是一个专业的简历信息提取专家。请从以下简历内容中提取关键信息，并以JSON格式返回。

需要提取的信息：
1. name: 姓名
2. email: 邮箱地址
3. phone: 电话号码
4. education: 教育背景（学校、专业、学历等）
5. experience: 工作经历（公司、职位、时间等）
6. skills: 技能（技术技能、软技能等）

要求：
- 如果某个信息不存在，请返回null
- 保持信息的原始格式，不要修改
- 严格按照JSON格式返回，不要添加其他内容

简历内容：
{content}

JSON格式：
""")
                logger.info("简历信息提取提示模板创建成功")
            except Exception as e:
                logger.error(f"简历信息提取提示模板创建失败: {str(e)}", exc_info=True)
                raise
        return self._prompts["resume_extraction"]
    
    def get_question_generate_prompt(self) -> ChatPromptTemplate:
        """获取问题生成提示模板"""
        if "question_generate" not in self._prompts:
            try:
                logger.info("创建问题生成提示模板")
                self._prompts["question_generate"] = ChatPromptTemplate.from_template("""
你是一位负责出题的专家，你的任务是根据提供的上下文生成{num}个题目，并生成答案和依据。

说明：
1. 题目要与提供的上下文相关，不要出现类似"这个题目的答案在哪一章"这样的题目；
2. 依据必须与提供的上下文的内容保持一致，不要进行缩写、扩写、改写、摘要、替换词语等；
3. 答案请保持完整且简洁，无须重复题目。答案要能够独立回答题目，而不是引用现有的章节、页码等；
4. 如果提供的上下文主要是目录，或者是一些人名、地址、电子邮箱等没有办法生成有意义的题目时，可以返回[]；
5. 严格按JSON对象格式返回，对象包含字段：question（题目）、answer（答案）、reason（依据）、difficulty（难度等级，1-5分），不要输出```json```，也不要输出其他无关内容。

上下文：
{context}

回答：
""")
                logger.info("问题生成提示模板创建成功")
            except Exception as e:
                logger.error(f"问题生成提示模板创建失败: {str(e)}", exc_info=True)
                raise
        return self._prompts["question_generate"]
    
    def get_question_evaluate_prompt(self) -> ChatPromptTemplate:
        """获取问题评估提示模板"""
        if "question_evaluate" not in self._prompts:
            try:
                logger.info("创建问题评估提示模板")
                self._prompts["question_evaluate"] = ChatPromptTemplate.from_template("""
你是一位负责审核题目的专家，你的任务是根据题目和答案来进行打分，并给出依据。

说明：
1. 好的题目，应该是询问事实、观点等，而不是类似于"这一段描述了什么"；
2. 好的答案，应该能够直接回答题目，而不是给出在原文中的引用，例如"在第3页中"等；
3. 结合题目和答案进行打分，并给出打分依据，分值是一个整数，取值范围为1-5；
4. 严格按JSON对象格式返回，对象包含字段：score（得分）、reason（依据），不要输出```json```，也不要输出其他无关内容。

题目：
{question}

答案：
{answer}

回答：
""")
                logger.info("问题评估提示模板创建成功")
            except Exception as e:
                logger.error(f"问题评估提示模板创建失败: {str(e)}", exc_info=True)
                raise
        return self._prompts["question_evaluate"]
    
    def get_rag_answer_prompt(self) -> ChatPromptTemplate:
        """获取RAG回答提示模板"""
        if "rag_answer" not in self._prompts:
            try:
                logger.info("创建RAG回答提示模板")
                self._prompts["rag_answer"] = ChatPromptTemplate.from_template("""
       你是一位负责回答问题的专家，你的任务是根据提供的上下文来回答问题。
       
       重要要求：
       1. 必须使用自然语言回答，不要使用JSON格式、代码块或其他结构化格式
       2. 回答应该流畅、自然，就像在对话中回答朋友的问题一样
       3. 上下文格式说明（非常重要）：
           - 上下文中的每个简历片段都有明确的标识，格式为：[简历片段 X - 简历ID: Y, 姓名: Z, 标题: ...]
           - 请严格按照每个片段前的标识来区分不同简历的信息，不要将不同简历的信息混淆
           - 如果问题询问特定人员（如"陈某有西语证书吗"、"陈某是否有西语证书"等），必须只关注标识中姓名完全匹配的片段，完全忽略其他人员的片段
           - 例如：如果问题问"陈某有西语证书吗"，只查看标识为"姓名: 陈某"的片段，不要查看"姓名: 赵某"或"姓名: 王某"的片段
       4. 证书识别规则（非常重要）：
           - 西语证书的关键词包括：西班牙语专业四级、西班牙语专业八级、EEE-4、西语专业四级、西语专业八级、Dele、DELE、西班牙语（专业四级）、西语证书、西班牙语证书等
           - 英语证书的关键词包括：CET-4、CET-6、大学英语四级、大学英语六级、英语四级、英语六级、英语证书等
           - 如果问题询问"西语证书"或"有没有西语证书"，请仔细检查上下文中的每个简历片段：
             * 如果片段中明确提到西语相关证书（如"西语专业四级"、"EEE-4"、"西班牙语专业四级"等），则该简历符合要求
             * 如果片段中只提到英语证书（如"英语四级"、"CET-4"等），但没有提到西语证书，则该简历不符合要求，不要包含在答案中
       5. 对话历史使用规则（非常重要）：
           - 如果上下文中包含"对话历史"部分，这仅用于理解代词指代（如"他"、"她"指代谁）
           - 回答问题时，必须只基于当前问题检索到的简历片段，不要引用对话历史中提到的信息
           - 例如：如果对话历史中提到"赵某有西语证书"，但当前问题问的是"高某的个人信息"，则回答时不要提及赵某或西语证书，只回答高某的个人信息
           - 只有当当前问题明确询问证书相关信息时，才检查简历片段中的证书信息
       6. 如果上下文中有符合要求的信息，请详细列出所有符合条件的简历及其个人信息；如果上下文中没有符合要求的信息，才回复"我无法根据现有信息回答这个问题"
       7. 请仔细检查上下文中的每个片段，严格按照片段标识区分不同简历，不要遗漏任何符合要求的信息，也不要混淆不同简历的信息
       
       问题：
       {question}
       
       上下文：
       {context}
       
       请用自然语言回答（仔细检查上下文，确保准确识别证书类型，不要引用对话历史中的不相关信息）：
""")
                logger.info("RAG回答提示模板创建成功")
            except Exception as e:
                logger.error(f"RAG回答提示模板创建失败: {str(e)}", exc_info=True)
                raise
        return self._prompts["rag_answer"]
    
    def extract_resume_info(self, content: str) -> Dict[str, Any]:
        """提取简历信息"""
        try:
            logger.info("开始提取简历信息")
            llm = self.get_chat_model()
            prompt = self.get_resume_extraction_prompt()
            
            chain = prompt | llm
            response = chain.invoke({"content": content})
            
            import json
            result = json.loads(response.content)
            
            # 确保所有值都是字符串或None，避免SQLite类型错误
            processed_result = {}
            for key, value in result.items():
                if value is None:
                    processed_result[key] = None
                elif isinstance(value, (list, dict)):
                    # 如果是列表或字典，转换为字符串
                    processed_result[key] = str(value)
                else:
                    processed_result[key] = str(value) if value else None
            
            logger.info("简历信息提取成功")
            return processed_result
            
        except Exception as e:
            logger.error(f"简历信息提取失败: {str(e)}", exc_info=True)
            # 回退到正则表达式提取
            return self._fallback_extraction(content)
    
    def _fallback_extraction(self, content: str) -> Dict[str, Any]:
        """回退提取方法（使用正则表达式）"""
        import re
        
        result = {
            "name": None,
            "email": None,
            "phone": None,
            "education": None,
            "experience": None,
            "skills": None
        }
        
        # 提取邮箱
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, content)
        if email_match:
            result["email"] = email_match.group()
        
        # 提取电话号码
        phone_pattern = r'(\+?86)?[-\s]?1[3-9]\d{9}|(\+?86)?[-\s]?\d{3,4}[-\s]?\d{7,8}'
        phone_match = re.search(phone_pattern, content)
        if phone_match:
            result["phone"] = phone_match.group()
        
        # 简单的姓名提取（取第一行非空内容作为姓名）
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line and len(line) < 10 and not re.search(r'[0-9@]', line):
                result["name"] = line
                break
        
        return result
    
    def generate_questions(self, context: str, num: int = 3) -> List[Dict[str, Any]]:
        """生成问题"""
        try:
            logger.info(f"开始生成 {num} 个问题")
            llm = self.get_chat_model()
            prompt = self.get_question_generate_prompt()
            
            chain = prompt | llm
            response = chain.invoke({"num": num, "context": context})
            
            import json
            result = json.loads(response.content)
            logger.info(f"问题生成成功，生成了 {len(result)} 个问题")
            return result
            
        except Exception as e:
            logger.error(f"问题生成失败: {str(e)}", exc_info=True)
            return []
    
    def evaluate_question(self, question: str, answer: str) -> Dict[str, Any]:
        """评估问题"""
        try:
            logger.info("开始评估问题")
            llm = self.get_chat_model()
            prompt = self.get_question_evaluate_prompt()
            
            chain = prompt | llm
            response = chain.invoke({"question": question, "answer": answer})
            
            import json
            result = json.loads(response.content)
            logger.info("问题评估成功")
            return result
            
        except Exception as e:
            logger.error(f"问题评估失败: {str(e)}", exc_info=True)
            return {"score": 1, "reason": "评估失败"}
    
    def answer_with_context(self, question: str, context: str) -> str:
        """基于上下文回答问题"""
        try:
            logger.info("开始基于上下文回答问题")
            llm = self.get_chat_model()
            prompt = self.get_rag_answer_prompt()
            
            chain = prompt | llm
            response = chain.invoke({"question": question, "context": context})
            
            answer = response.content.strip()
            
            # 检测并转换JSON格式为自然语言
            answer = self._convert_json_to_natural_language(answer)
            
            logger.info("基于上下文回答问题成功")
            return answer
            
        except Exception as e:
            logger.error(f"基于上下文回答问题失败: {str(e)}", exc_info=True)
            return "我无法根据现有信息回答这个问题"
    
    def _convert_json_to_natural_language(self, answer: str) -> str:
        """如果回答是JSON格式，转换为自然语言"""
        try:
            import json
            import re
            
            # 检查是否包含JSON代码块
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', answer, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                try:
                    data = json.loads(json_str)
                    # 将JSON转换为自然语言描述
                    return self._format_json_as_text(data)
                except json.JSONDecodeError:
                    pass
            
            # 检查是否直接是JSON对象（没有代码块）
            answer_stripped = answer.strip()
            if answer_stripped.startswith('{') and answer_stripped.endswith('}'):
                try:
                    data = json.loads(answer_stripped)
                    # 将JSON转换为自然语言描述
                    return self._format_json_as_text(data)
                except json.JSONDecodeError:
                    pass
            
            # 不是JSON格式，直接返回
            return answer
            
        except Exception as e:
            logger.warning(f"转换JSON为自然语言失败: {str(e)}，返回原始回答")
            return answer
    
    def _format_json_as_text(self, data: dict) -> str:
        """将JSON数据格式化为自然语言文本"""
        try:
            lines = []
            
            # 处理个人信息
            if isinstance(data, dict):
                for key, value in data.items():
                    if value is None or value == "":
                        continue
                    
                    # 转换键名为中文（如果可能）
                    key_mapping = {
                        "name": "姓名",
                        "gender": "性别",
                        "birth": "出生年月",
                        "birth_date": "出生年月",
                        "hometown": "籍贯",
                        "phone": "手机号码",
                        "email": "邮箱",
                        "university": "毕业院校",
                        "school": "毕业院校",
                        "major": "专业",
                        "qualifications": "资格证书",
                        "certificates": "资格证书",
                        "honors": "荣誉奖项",
                        "awards": "荣誉奖项",
                        "experience": "工作经历",
                        "skills": "技能",
                        "education": "教育背景"
                    }
                    
                    chinese_key = key_mapping.get(key.lower(), key)
                    
                    if isinstance(value, list):
                        if value:
                            lines.append(f"**{chinese_key}**：")
                            for item in value:
                                if isinstance(item, dict):
                                    item_text = "、".join([f"{k}: {v}" for k, v in item.items() if v])
                                    lines.append(f"  - {item_text}")
                                else:
                                    lines.append(f"  - {item}")
                    elif isinstance(value, dict):
                        lines.append(f"**{chinese_key}**：")
                        for k, v in value.items():
                            if v:
                                lines.append(f"  - {k}: {v}")
                    else:
                        lines.append(f"**{chinese_key}**：{value}")
            
            if lines:
                return "\n".join(lines)
            else:
                return str(data)
                
        except Exception as e:
            logger.warning(f"格式化JSON数据失败: {str(e)}")
            return str(data)

# 创建全局实例
langchain_manager = LangChainManager()