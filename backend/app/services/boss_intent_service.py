#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOSS意图服务 - 负责在对话中识别BOSS操作意图并生成指令
"""

import logging
import asyncio
from typing import List, Dict, Any, Generator

from app.services.langchain_manager import langchain_manager

logger = logging.getLogger(__name__)


class BOSSIntentService:
    """BOSS意图服务"""
    
    def __init__(self):
        logger.info("BOSSIntentService初始化完成")
    
    def _analyze_boss_intent_sync(self, question: str) -> bool:
        """同步版本的BOSS意图分析（用于同步生成器中）"""
        try:
            question_lower = question.lower()
            
            # 明确的BOSS操作关键词组合（必须同时出现或明确指示）
            # 1. 明确的BOSS网站操作指示
            explicit_boss_indicators = [
                "在boss" in question_lower,
                "在直聘" in question_lower,
                "boss上" in question_lower,
                "直聘上" in question_lower,
                "打开boss" in question_lower,
                "打开直聘" in question_lower,
                "去boss" in question_lower,
                "去直聘" in question_lower,
            ]
            
            # 2. 明确的BOSS操作动作组合
            boss_operation_patterns = [
                # 搜索候选人（必须同时包含"搜索"和"候选人"，且明确是BOSS操作）
                ("搜索" in question_lower and "候选人" in question_lower and 
                 ("boss" in question_lower or "直聘" in question_lower)),
                # 发送消息
                ("发送" in question_lower and "消息" in question_lower and 
                 ("boss" in question_lower or "直聘" in question_lower)),
                ("回复" in question_lower and "消息" in question_lower and 
                 ("boss" in question_lower or "直聘" in question_lower)),
                # 获取未读消息
                "未读消息" in question_lower,
                ("获取" in question_lower and "消息" in question_lower and 
                 ("boss" in question_lower or "直聘" in question_lower)),
                # 明确的BOSS搜索指令
                ("帮我" in question_lower or "请" in question_lower) and 
                "搜索" in question_lower and 
                ("候选人" in question_lower or "简历" in question_lower) and
                ("boss" in question_lower or "直聘" in question_lower),
            ]
            
            # 如果包含明确的BOSS网站指示，直接返回True
            if any(explicit_boss_indicators):
                logger.info(f"检测到明确的BOSS网站指示: {question}")
                return True
            
            # 如果匹配明确的BOSS操作模式，返回True
            if any(boss_operation_patterns):
                logger.info(f"检测到明确的BOSS操作模式: {question}")
                return True
            
            # RAG查询常见模式（如果包含这些，通常不是BOSS操作）
            rag_query_indicators = [
                # 查询已存储的信息
                ("给我" in question_lower or "显示" in question_lower or "列出" in question_lower or 
                 "查询" in question_lower or "查找" in question_lower) and
                ("简历" in question_lower or "个人信息" in question_lower or "信息" in question_lower) and
                "boss" not in question_lower and "直聘" not in question_lower,
                # 询问具体属性（证书、技能、经验等）
                ("证书" in question_lower or "技能" in question_lower or "经验" in question_lower or 
                 "学历" in question_lower or "教育" in question_lower or "工作经历" in question_lower) and
                "搜索" not in question_lower and "boss" not in question_lower and "直聘" not in question_lower,
                # 询问"有哪些"、"什么"、"哪个"等（通常是查询，不是操作）
                ("有哪些" in question_lower or "什么" in question_lower or "哪个" in question_lower or 
                 "谁" in question_lower) and
                "boss" not in question_lower and "直聘" not in question_lower,
            ]
            
            # 如果明确是RAG查询模式，返回False
            if any(rag_query_indicators):
                logger.info(f"检测到RAG查询模式，不是BOSS操作: {question}")
                return False
            
            # 默认情况：如果没有明确的BOSS指示，也不是明确的RAG查询，返回False
            # 这样可以避免误判，优先使用RAG查询
            logger.info(f"未检测到明确的BOSS操作指示，默认使用RAG查询: {question}")
            return False
            
        except Exception as e:
            logger.error(f"分析BOSS意图失败: {str(e)}", exc_info=True)
            # 出错时默认返回False，避免误判
            return False
    
    async def analyze_boss_intent(self, question: str) -> bool:
        """分析是否需要BOSS操作（精确判断，避免误判RAG查询）"""
        # 异步版本直接调用同步版本（因为逻辑本身不需要异步）
        return self._analyze_boss_intent_sync(question)
    
    async def generate_answer_with_instructions(self, question: str, chat_history: List[Dict[str, str]]) -> str:
        """生成包含BOSS操作指令的回答"""
        try:
            history_text = self._format_chat_history(chat_history)
            
            instruction_prompt = f"""
你是一个智能招聘助手，可以帮助用户在BOSS直聘网站上执行操作。

当前问题：{question}

对话历史：
{history_text}

当用户需要执行BOSS操作时，你需要在回答中嵌入JSON格式的指令，以便前端自动执行。

可用指令类型：
1. boss_search - 搜索候选人
   - params.keywords: 搜索关键词（必需）
   - params.filters: 筛选条件（可选）
   - params.limit: 结果数量限制（可选，默认10）

2. boss_get_messages - 获取未读消息
   - params: {{}} （无参数）

3. boss_send_message - 发送消息
   - params.resumeId: 简历ID（必需）
   - params.message: 消息内容（必需）

指令格式示例：
```json
{{
  "instructions": [
    {{
      "type": "boss_search",
      "params": {{
        "keywords": "Python工程师",
        "limit": 10
      }}
    }}
  ]
}}
```

请根据用户的问题生成合适的回答和指令。回答应该用自然语言，指令应该嵌入在JSON代码块中。
"""
            llm = langchain_manager.get_chat_model()
            response = llm.invoke(instruction_prompt)
            return response.content.strip()
                
        except Exception as e:
            logger.error(f"生成包含指令的回答失败: {str(e)}", exc_info=True)
            return "抱歉，我无法处理您的BOSS操作请求。"
    
    def stream_answer_with_instructions(self, question: str, chat_history: List[Dict[str, str]]) -> Generator[str, None, None]:
        """流式生成包含BOSS操作指令的回答"""
        try:
            history_text = self._format_chat_history(chat_history)
            
            instruction_prompt = f"""
你是一个智能招聘助手，可以帮助用户在BOSS直聘网站上执行操作。

当前问题：{question}

对话历史：
{history_text}

当用户需要执行BOSS操作时，你需要在回答中嵌入JSON格式的指令，以便前端自动执行。

可用指令类型：
1. boss_search - 搜索候选人
2. boss_get_messages - 获取未读消息
3. boss_send_message - 发送消息

请根据用户的问题生成合适的回答和指令。回答应该用自然语言，指令应该嵌入在JSON代码块中。
"""
            llm = langchain_manager.get_chat_model()
            for chunk in llm.stream(instruction_prompt):
                if chunk.content:
                    yield chunk.content
            
            logger.info("流式生成包含指令的回答完成")
            
        except Exception as e:
            logger.error(f"流式生成包含指令的回答失败: {str(e)}", exc_info=True)
            yield "抱歉，我无法处理您的请求。"
    
    async def answer_with_mcp(self, question: str, chat_history: List[Dict[str, str]], db) -> Dict[str, Any]:
        """生成回答（包含BOSS指令）

        注意：此方法只处理BOSS操作，如果不是BOSS操作会抛出异常，由上层处理RAG查询
        """
        logger.info(f"开始生成回答（包含BOSS指令）: {question}")

        # 1. 判断是否需要调用BOSS操作
        needs_boss_operation = await self.analyze_boss_intent(question)
        
        if not needs_boss_operation:
            # 不是BOSS操作，抛出异常让上层处理RAG查询
            raise ValueError("不是BOSS操作，需要使用RAG查询")

        # 2. 生成包含指令的回答
        answer = await self.generate_answer_with_instructions(question, chat_history)

        return {
            "answer": answer,
            "sources": [],
            "search_type": "boss_operation",
            "total_sources": 0,
            "boss_operation": {"success": True, "operation": "instruction_generated"}
        }
    
    def stream_answer_with_mcp(self, question: str, chat_history: List[Dict[str, str]], db) -> Generator[str, None, None]:
        """流式生成回答（包含BOSS指令）

        注意：此方法只处理BOSS操作，如果不是BOSS操作会抛出异常，由上层处理RAG查询
        """
        # 判断是否需要BOSS操作（使用同步方法，避免事件循环冲突）
        needs_boss_operation = self._analyze_boss_intent_sync(question)
        
        if not needs_boss_operation:
            # 不是BOSS操作，抛出异常让上层处理RAG查询
            raise ValueError("不是BOSS操作，需要使用RAG查询")
        
        # 流式生成包含指令的回答
        for chunk in self.stream_answer_with_instructions(question, chat_history):
            yield chunk
    
    def _format_chat_history(self, chat_history: List[Dict[str, str]]) -> str:
        """格式化对话历史为文本"""
        if not chat_history:
            return "无"
        
        history_text = ""
        for msg in chat_history[-6:]:  # 只取最近6轮对话
            role_name = "用户" if msg["role"] == "user" else "助手"
            history_text += f"{role_name}: {msg['content']}\n"
        
        return history_text

