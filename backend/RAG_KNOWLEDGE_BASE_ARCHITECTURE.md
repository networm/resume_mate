# RAG知识库架构文档

## 📋 文档编写计划

本文档将分多个步骤完成，确保内容完整且易于理解。

### 第一步：架构概述与核心组件（当前步骤）
- 架构总览
- 系统组件图
- 核心服务介绍

### 第二步：数据流程与检索策略
- 数据索引流程
- 检索流程（单跳/多跳）
- 检索策略详解

### 第三步：意图处理与文档处理
- 意图识别机制
- 文档过滤与格式化
- 智能过滤逻辑

### 第四步：技术实现细节
- 向量数据库集成
- LLM集成
- 关键词扩展机制

### 第五步：性能优化与扩展性
- 性能优化策略
- 扩展性设计
- 最佳实践

---

## 第一步：架构概述与核心组件

### 1. 架构总览

RAG（Retrieval-Augmented Generation）知识库系统是一个基于检索增强生成技术的智能问答系统，主要用于简历知识库的查询和问答。

#### 1.1 系统架构图

```
┌─────────────────────────────────────────────────────────────┐
│                      API层 (FastAPI)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ chat.py  │  │resume.py │  │knowledge │  │search.py │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  │
└───────┼──────────────┼──────────────┼──────────────┼───────┘
        │              │              │              │
┌───────┼──────────────┼──────────────┼──────────────┼───────┐
│       │              │              │              │       │
│  ┌────▼────────────────────────────────────────────▼──┐   │
│  │      MultiTurnRAGService (主协调器)                │   │
│  └────┬───────────┬───────────┬───────────┬──────────┘   │
│       │           │           │           │               │
│  ┌────▼───┐  ┌────▼───┐  ┌────▼───┐  ┌────▼───┐         │
│  │RAG     │  │Intent  │  │Document│  │BOSS    │         │
│  │Service │  │Processor│ │Processor│ │Intent  │         │
│  └────┬───┘  └────────┘  └────┬───┘  └────────┘         │
│       │                       │                          │
│  ┌────▼───────────────────────▼──────────────────────┐  │
│  │         LangChainManager (LLM管理)                 │  │
│  └───────────────────────────────────────────────────┘  │
│                                                          │
│  ┌──────────────────┐  ┌──────────────────┐            │
│  │   KnowledgeService│  │   RAGService     │            │
│  │   (索引管理)      │  │   (检索服务)      │            │
│  └────────┬─────────┘  └────────┬─────────┘            │
└───────────┼──────────────────────┼──────────────────────┘
            │                      │
    ┌────────▼──────────┐  ┌───────▼────────┐
    │   ChromaDB        │  │   SQLite/      │
    │   (向量数据库)     │  │   PostgreSQL   │
    │                    │  │   (关系数据库) │
    └────────────────────┘  └────────────────┘
```

#### 1.2 核心设计理念

1. **分层架构**：API层 → 服务层 → 数据层，职责清晰
2. **服务解耦**：各服务独立，通过依赖注入组合
3. **智能检索**：支持语义搜索、关键词搜索、混合搜索
4. **意图驱动**：基于LLM的意图识别，动态选择检索策略
5. **多轮对话**：支持上下文理解和代词指代

### 2. 核心组件

#### 2.1 MultiTurnRAGService - 主协调器

**职责**：协调RAG检索、意图识别、文档处理等各个组件，是系统的核心协调器。

**主要方法**：
- `answer_with_context()` - 单跳检索回答
- `stream_answer_with_context()` - 流式单跳检索回答
- `answer_with_multi_hop()` - 多跳检索回答
- `stream_answer_with_multi_hop()` - 流式多跳检索回答

**工作流程**：
1. 接收用户问题
2. 调用IntentProcessor提取查询意图
3. 根据意图选择检索策略（RAGService）
4. 调用DocumentProcessor过滤和格式化文档
5. 使用LangChainManager生成最终回答

#### 2.2 RAGService - 检索服务

**职责**：提供向量检索、语义搜索、关键词搜索、混合搜索等功能。

**核心功能**：
- **语义搜索**：基于向量相似度的语义检索
- **关键词搜索**：支持关键词扩展的精确匹配
- **混合搜索**：结合语义和关键词的混合检索
- **多跳检索**：迭代式检索策略，逐步深入
- **精确查询**：通过resume_id精确查询特定简历

**技术实现**：
- 使用ChromaDB作为向量数据库
- 使用LangChain的Embeddings生成向量
- 支持关键词扩展（同义词、相关词）

#### 2.3 KnowledgeService - 知识库服务

**职责**：管理知识库的索引建立、删除和统计。

**核心功能**：
- `index_resume()` - 为单个简历建立向量索引
- `index_all_resumes()` - 批量建立索引
- `remove_resume_index()` - 删除简历索引
- `get_stats()` - 获取知识库统计信息

**索引流程**：
1. 获取简历内容
2. 使用TextSplitter分割文本
3. 生成嵌入向量
4. 存储到ChromaDB

#### 2.4 IntentProcessor - 意图处理器

**职责**：查询意图提取、多跳判断、搜索限制确定。

**意图类型**：
- `specific_person` - 特定人员查询（如"陈某有西语证书吗"）
- `attribute_filter` - 属性筛选查询（如"有西语证书的简历"）
- `general` - 一般查询

**核心方法**：
- `extract_query_intent()` - 使用LLM提取查询意图
- `needs_multi_hop()` - 判断是否需要多跳检索
- `determine_search_limit()` - 动态确定搜索数量
- `extract_name_from_question()` - 从问题中提取姓名
- `extract_name_from_chat_history()` - 从对话历史中提取姓名（处理代词指代）

#### 2.5 DocumentProcessor - 文档处理器

**职责**：文档过滤、去重、内容提取、格式化。

**核心功能**：
- `filter_and_format_documents()` - 基于查询意图智能过滤文档
- `deduplicate_documents()` - 根据姓名和内容相似度去重
- `extract_age_from_content()` - 提取年龄信息
- `extract_certificates_from_content()` - 提取证书信息
- `extract_skills_from_content()` - 提取技能信息
- `expand_certificate_synonyms()` - 扩展证书同义词

**过滤条件支持**：
- 姓名过滤
- 年龄过滤（支持运算符：<=, >=, <, >, ==）
- 城市过滤
- 技能过滤
- 证书过滤（支持同义词匹配）
- 薪资过滤

#### 2.6 LangChainManager - LLM管理器

**职责**：统一管理LangChain相关组件，提供单例模式。

**管理内容**：
- Embeddings模型（Qwen/Qwen3-Embedding-8B）
- Chat模型（Qwen/Qwen3-8B）
- TextSplitter（文本分割器）
- Prompt模板（RAG回答提示、简历提取提示等）

---

**第一步完成** ✅

---

## 第二步：数据流程与检索策略

### 1. 数据索引流程

#### 1.1 简历上传与处理流程

```
用户上传PDF简历
    │
    ▼
FastAPI路由 (resume.py)
    │
    ├─→ 计算内容哈希（去重检查）
    ├─→ ResumeService.get_resume_by_content_hash() 检查重复
    ├─→ ResumeService.create_resume() 创建简历记录
    │   └─→ 状态：processing_status = 'processing'
    │
    └─→ 后台任务 (FileProcessor.process_resume_async())
        │
        ├─→ 提取PDF文本内容
        │   └─→ 使用PDF工具提取文本
        │
        ├─→ AI提取关键信息 (AIExtractor.extract_resume_info())
        │   └─→ 使用LLM提取：姓名、邮箱、电话、教育背景等
        │
        ├─→ 更新简历记录
        │   └─→ 状态：processing_status = 'completed'
        │
        └─→ 建立向量索引 (KnowledgeService.index_resume())
            │
            ├─→ 删除旧索引（如果存在）
            ├─→ 文本分割 (TextSplitter)
            │   └─→ chunk_size=1000, chunk_overlap=200
            ├─→ 生成嵌入向量 (Embeddings)
            │   └─→ 模型：Qwen/Qwen3-Embedding-8B
            └─→ 存储到ChromaDB
                └─→ 元数据：resume_id, title, filename, chunk_id
```

#### 1.2 文本分割策略

**配置参数**：
- `chunk_size`: 1000 字符
- `chunk_overlap`: 200 字符
- `length_function`: 字符长度

**分割器类型**：`RecursiveCharacterTextSplitter`

**分割逻辑**：
1. 优先按段落分割
2. 其次按句子分割
3. 最后按字符分割
4. 保持重叠区域，确保上下文连续性

#### 1.3 向量化流程

**嵌入模型**：Qwen/Qwen3-Embedding-8B

**向量化步骤**：
1. 对每个文本块调用 `embed_documents()`
2. 生成固定维度的向量表示
3. 向量存储在ChromaDB中，用于相似度计算

**元数据存储**：
```python
{
    "resume_id": 123,
    "title": "简历标题",
    "filename": "resume.pdf",
    "chunk_id": 0
}
```

### 2. 检索流程详解

#### 2.1 单跳检索流程

单跳检索是最常用的检索方式，适用于可以直接通过一次查询回答的问题。

```
用户问题
    │
    ▼
MultiTurnRAGService.answer_with_context()
    │
    ├─→ IntentProcessor.extract_query_intent()
    │   └─→ 提取查询意图和过滤条件
    │
    ├─→ 根据意图选择检索策略
    │   │
    │   ├─→ specific_person + name
    │   │   └─→ 1. 从数据库查询resume_id
    │   │       └─→ 2. RAGService.search_by_resume_id() 精确查询
    │   │
    │   ├─→ attribute_filter + filters
    │   │   └─→ RAGService.keyword_search() 关键词检索
    │   │
    │   └─→ general
    │       └─→ RAGService.hybrid_search() 混合检索
    │
    ├─→ DocumentProcessor.filter_and_format_documents()
    │   └─→ 基于查询意图过滤文档
    │
    └─→ LangChainManager生成回答
        └─→ 使用RAG提示模板 + 上下文生成答案
```

#### 2.2 多跳检索流程

多跳检索适用于需要多次查询才能回答的复杂问题。

**示例问题**："有西语证书的人中，谁的年龄最小？"

```
用户问题
    │
    ▼
MultiTurnRAGService.answer_with_multi_hop()
    │
    ├─→ IntentProcessor.extract_query_intent()
    │
    └─→ RAGService.multi_hop_search()
        │
        ├─→ 第1跳：检索"西语证书"
        │   └─→ 找到所有有西语证书的简历
        │
        ├─→ 累积上下文
        │
        ├─→ LLM判断是否需要继续检索
        │   └─→ _determine_next_hop()
        │
        ├─→ 第2跳：检索"年龄"信息
        │   └─→ 基于第1跳结果，检索年龄
        │
        ├─→ 累积上下文
        │
        ├─→ LLM判断是否已获得足够信息
        │
        └─→ 合并所有跳的检索结果
            └─→ 返回最终文档列表
```

**多跳检索特点**：
- 最大跳数：3跳（可配置）
- 每跳检索数量：5个文档（可配置）
- 使用LLM动态判断是否需要继续检索
- 自动生成下一跳的查询语句

### 3. 检索策略详解

#### 3.1 语义搜索 (Semantic Search)

**原理**：基于向量相似度的语义检索

**流程**：
1. 将查询问题转换为向量
2. 在ChromaDB中计算余弦相似度
3. 返回最相似的文档

**适用场景**：
- 一般性查询
- 需要理解语义的问题
- 问题表述与文档表述不完全一致的情况

**代码示例**：
```python
# 生成查询向量
query_embedding = embeddings_model.embed_query(query)

# 在ChromaDB中搜索
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=limit
)
```

#### 3.2 关键词搜索 (Keyword Search)

**原理**：基于关键词扩展的精确匹配

**特点**：
- 支持关键词扩展（同义词、相关词）
- 可指定resume_id进行精确过滤
- 适合属性筛选查询

**关键词扩展机制**：
```python
keyword_expansions = {
    "西语": ["西班牙语", "西语", "EEE-4", "西班牙语专业四级"],
    "西语证书": ["西班牙语证书", "西班牙语专业四级", "DELE", "DELE"],
    "英语": ["英语", "CET-4", "CET-6", "大学英语四级"],
    # ... 更多扩展
}
```

**扩展逻辑**：
1. 识别查询中的关键词
2. 查找对应的同义词列表
3. 将同义词添加到查询中
4. 使用扩展后的查询进行检索

**适用场景**：
- 属性筛选查询（如"有西语证书的简历"）
- 特定人员查询（配合resume_id过滤）
- 需要精确匹配的场景

#### 3.3 混合搜索 (Hybrid Search)

**原理**：结合语义搜索和关键词搜索的结果

**流程**：
1. 并行执行语义搜索和关键词搜索
2. 合并结果并去重（基于resume_id）
3. 按相似度排序
4. 返回前N个结果

**去重策略**：
- 优先使用resume_id去重
- 如果resume_id不存在，使用content去重
- 避免同一份简历的不同片段被重复返回

**适用场景**：
- 需要兼顾语义理解和精确匹配的查询
- 默认检索策略
- 复杂查询场景

#### 3.4 精确查询 (Search by Resume ID)

**原理**：通过resume_id直接查询特定简历的所有片段

**流程**：
1. 从关系数据库查询resume_id（通过姓名）
2. 使用ChromaDB的where条件精确查询
3. 返回该简历的所有文档片段

**适用场景**：
- 特定人员查询（如"陈某有西语证书吗"）
- 需要获取完整简历信息的场景

### 4. 检索策略选择逻辑

系统根据查询意图自动选择最合适的检索策略：

```python
if query_type == "specific_person" and filters.get("name"):
    # 特定人员查询 → 精确查询
    resume_id = db.query(Resume).filter(Resume.name == name).first().id
    documents = rag_service.search_by_resume_id(resume_id, limit * 2)
    
elif query_type == "attribute_filter" and filters:
    # 属性筛选 → 关键词搜索
    keywords = extract_keywords_from_filters(filters)
    documents = rag_service.keyword_search(keywords, limit)
    
else:
    # 一般查询 → 混合搜索
    documents = rag_service.hybrid_search(question, limit)
```

**策略选择原则**：
1. **精确性优先**：特定人员查询优先使用精确查询
2. **效率优先**：属性筛选使用关键词搜索，速度快
3. **全面性优先**：一般查询使用混合搜索，覆盖面广

### 5. 检索数量动态调整

系统会根据问题类型动态调整检索数量：

**全面检索模式**（limit=20）：
- "给我有X的简历"
- "有哪些X"
- "有多少X"
- "几份/几个X"
- "所有/全部X简历"

**精确检索模式**（limit=5）：
- 特定人员查询
- 特定问题查询

**动态调整逻辑**：
```python
def determine_search_limit(question: str) -> int:
    if "给我有" in question and "的简历" in question:
        return 20  # 全面检索
    elif "有哪些" in question or "有多少" in question:
        return 20  # 全面检索
    else:
        return 5   # 精确检索
```

---

**第二步完成** ✅

---

## 第三步：意图处理与文档处理

### 1. 意图识别机制

#### 1.1 意图提取流程

意图识别是整个RAG系统的核心，它决定了后续的检索策略和处理逻辑。

```
用户问题 + 对话历史
    │
    ▼
IntentProcessor.extract_query_intent()
    │
    ├─→ 构建LLM提示（包含对话历史）
    │   └─→ 提示模板包含：
    │       - 当前问题
    │       - 对话历史（最近6轮）
    │       - 任务说明
    │       - JSON格式要求
    │
    ├─→ 调用LLM提取意图
    │   └─→ 模型：Qwen/Qwen3-8B
    │
    └─→ 解析JSON结果
        └─→ 返回结构化意图对象
```

#### 1.2 意图类型详解

**1. specific_person（特定人员查询）**

**特征**：
- 问题中包含特定人员姓名
- 询问该人员的特定属性
- 可能包含代词指代（"他"、"她"）

**示例**：
- "陈某有西语证书吗？"
- "他有西语证书吗？"（需要从对话历史推断"他"指谁）
- "给我张三的联系方式"

**提取的过滤条件**：
```json
{
    "query_type": "specific_person",
    "filters": {
        "name": ["陈某"],
        "certificates": ["西语证书"]  // 可选
    }
}
```

**2. attribute_filter（属性筛选查询）**

**特征**：
- 根据属性筛选候选人
- 不针对特定人员
- 可能包含多个筛选条件

**示例**：
- "给我有西语证书的简历"
- "年纪不超过20岁的候选者"
- "期望城市是上海的候选者"

**提取的过滤条件**：
```json
{
    "query_type": "attribute_filter",
    "filters": {
        "certificates": ["西语证书"],
        "age": {"operator": "<=", "value": 20},
        "city": ["上海"]
    }
}
```

**3. general（一般查询）**

**特征**：
- 不涉及特定人员或属性筛选
- 一般性知识查询
- 需要语义理解

**示例**：
- "Python工程师需要什么技能？"
- "简历中通常包含哪些信息？"

#### 1.3 代词指代处理

系统支持从对话历史中推断代词指代的对象。

**处理流程**：
```
当前问题："他有西语证书吗？"
    │
    ├─→ 检测到代词"他"
    │
    ├─→ 从对话历史中查找最近提到的姓名
    │   └─→ 查找模式：
    │       - "给我XXX的个人信息"
    │       - "XXX有"
    │       - "XXX的"
    │
    └─→ 提取姓名并替换代词
        └─→ 转换为："陈某有西语证书吗？"
```

**实现方法**：
```python
def extract_name_from_chat_history(chat_history):
    """从对话历史中提取最近提到的姓名"""
    # 从最近的10条消息中查找
    for msg in reversed(chat_history[-10:]):
        # 使用正则表达式匹配姓名模式
        matches = re.findall(name_patterns, msg['content'])
        if matches:
            return matches[0]  # 返回第一个匹配的姓名
    return None
```

#### 1.4 多跳判断机制

系统使用LLM判断问题是否需要多跳检索。

**判断标准**：

**需要多跳的特征**：
- 需要先找到一个信息，然后基于这个信息再查询另一个信息
- 示例："有西语证书的人中，谁的年龄最小？"
  - 第1跳：找到有西语证书的人
  - 第2跳：比较这些人的年龄

**单跳的特征**：
- 可以直接通过一次查询回答
- 示例："陈某有西语证书吗？" → 直接查询陈某的证书信息

**判断流程**：
```python
def needs_multi_hop(question: str, query_intent: Dict) -> bool:
    # 快速判断：specific_person通常是单跳
    if query_intent.get("query_type") == "specific_person":
        return False
    
    # 使用LLM判断
    prompt = f"""判断以下问题是否需要多跳检索...
    问题：{question}
    ...
    请只回答"是"或"否"。
    """
    response = llm.invoke(prompt)
    return "是" in response.content
```

### 2. 文档过滤逻辑

#### 2.1 过滤流程

文档过滤是确保返回结果准确性的关键步骤。

```
检索到的文档列表
    │
    ├─→ 去重处理 (deduplicate_documents)
    │   └─→ 根据姓名和内容相似度去重
    │
    ├─→ 基于查询意图过滤
    │   │
    │   ├─→ 姓名过滤
    │   ├─→ 年龄过滤
    │   ├─→ 城市过滤
    │   ├─→ 技能过滤
    │   ├─→ 证书过滤（支持同义词）
    │   └─→ 薪资过滤
    │
    └─→ 格式化上下文
        └─→ 为每个文档片段添加标识
```

#### 2.2 去重机制

**去重策略**：
1. 基于resume_id去重（优先）
2. 基于姓名和内容相似度去重

**相似度计算**：
```python
def calculate_content_similarity(content1: str, content2: str) -> float:
    # 使用Jaccard相似度
    chars1 = set(re.sub(r'[\s\W]', '', content1.lower()))
    chars2 = set(re.sub(r'[\s\W]', '', content2.lower()))
    
    intersection = len(chars1 & chars2)
    union = len(chars1 | chars2)
    
    similarity = intersection / union if union > 0 else 0.0
    
    # 考虑长度差异
    len_ratio = min(len(content1), len(content2)) / max(len(content1), len(content2))
    similarity = similarity * len_ratio
    
    return similarity
```

**去重阈值**：相似度 > 0.9 视为重复

#### 2.3 过滤条件详解

**1. 姓名过滤**

```python
if filters.get("name"):
    if name not in filters["name"]:
        should_include = False
```

**2. 年龄过滤**

支持的操作符：`<=`, `>=`, `<`, `>`, `==`

```python
if filters.get("age"):
    age = extract_age_from_content(content)
    if age is not None:
        if not check_age_condition(age, filters["age"]):
            should_include = False
```

**年龄提取模式**：
- `XX岁`
- `年龄：XX`
- `XX周岁`
- `XXXX年出生`（计算年龄）

**3. 城市过滤**

```python
if filters.get("city"):
    cities = extract_cities_from_content(content)
    if cities:
        if not any(city in cities for city in filters["city"]):
            should_include = False
```

**城市提取模式**：
- `期望城市：XXX`
- `工作地点：XXX`
- `期望地点：XXX`

**4. 技能过滤**

```python
if filters.get("skills"):
    content_lower = content.lower()
    required_skills = [s.lower() for s in filters["skills"]]
    if not any(skill in content_lower for skill in required_skills):
        should_include = False
```

**5. 证书过滤（支持同义词）**

这是最复杂的过滤逻辑，因为需要处理同义词匹配。

```python
if filters.get("certificates"):
    cert_matched = False
    
    for cert in required_certs:
        # 展开证书同义词
        cert_synonyms = expand_certificate_synonyms(cert)
        
        # 方法1：检查提取的证书列表
        for extracted_cert in certificates:
            if any(synonym in extracted_cert.lower() 
                   for synonym in cert_synonyms_lower):
                cert_matched = True
                break
        
        # 方法2：在内容中直接搜索
        if not cert_matched:
            for synonym in cert_synonyms_lower:
                if synonym in content_lower:
                    cert_matched = True
                    break
        
        if cert_matched:
            break
    
    if not cert_matched:
        should_include = False
```

**6. 薪资过滤**

```python
if filters.get("salary_min") or filters.get("salary_max"):
    salary = extract_salary_from_content(content)
    if salary:
        if filters.get("salary_min") and salary < filters["salary_min"]:
            should_include = False
        if filters.get("salary_max") and salary > filters["salary_max"]:
            should_include = False
```

**薪资提取模式**：
- `XX-XXK`
- `XX-XX万`
- `期望薪资：XX`

### 3. 同义词扩展机制

#### 3.1 关键词扩展词典

系统内置了丰富的关键词扩展词典：

```python
keyword_expansions = {
    # 语言证书相关
    "西语": ["西班牙语", "西语", "EEE-4", "西班牙语专业四级", "西班牙语专业八级"],
    "西语证书": ["西班牙语证书", "西班牙语专业四级", "西班牙语专业八级", 
                "EEE-4", "西语专业四级", "西语专业八级", "Dele", "DELE"],
    "英语": ["英语", "CET-4", "CET-6", "大学英语四级", "大学英语六级"],
    "英语证书": ["英语证书", "CET-4", "CET-6", "大学英语四级", "大学英语六级"],
    
    # 技能相关
    "python": ["Python", "python", "PYTHON"],
    "java": ["Java", "java", "JAVA"],
    "golang": ["Golang", "Go语言", "Go", "golang"],
    
    # 学历相关
    "本科": ["本科", "学士", "大学", "本科毕业"],
    "硕士": ["硕士", "研究生", "硕士研究生"],
}
```

#### 3.2 扩展逻辑

**扩展流程**：
1. 识别查询中的关键词
2. 查找对应的同义词列表
3. 将同义词添加到查询中
4. 保留原始查询（特别是姓名）

**示例**：
```
原始查询："有西语证书的简历"
    │
    ├─→ 识别关键词："西语证书"
    ├─→ 查找同义词：["西班牙语证书", "西班牙语专业四级", "DELE", ...]
    └─→ 扩展查询："有西语证书的简历 西班牙语证书 西班牙语专业四级 DELE ..."
```

**姓名保护**：
- 在扩展过程中，系统会识别并保护姓名
- 使用正则表达式匹配2-4个中文字符作为潜在姓名
- 过滤掉常见非姓名词汇（"是否"、"有没有"等）

### 4. 文档格式化

#### 4.1 上下文格式化

过滤后的文档会被格式化为上下文，供LLM生成回答。

**格式化格式**：
```
[简历片段 1 - 简历ID: 123, 姓名: 陈某, 标题: 简历标题]
文档内容...

[简历片段 2 - 简历ID: 124, 姓名: 张某, 标题: 简历标题]
文档内容...
```

**格式化目的**：
1. 为每个片段添加明确的标识
2. 帮助LLM理解文档来源
3. 便于追踪答案来源

#### 4.2 对话历史格式化

对话历史仅用于理解代词指代，不会作为回答的依据。

**格式化格式**：
```
[对话历史 - 仅用于理解代词指代，回答时不要引用历史信息]
用户: 给我陈某的个人信息
助手: 陈某的个人信息如下...
用户: 他有西语证书吗？
```

**限制**：
- 只取最近6轮对话
- 明确标注仅用于理解代词指代
- 提示LLM不要引用历史信息

### 5. 智能过滤的特殊处理

#### 5.1 特定人员查询的特殊处理

当查询特定人员但没有找到匹配的属性时，系统会给出明确的"没有"回答。

**处理逻辑**：
```python
if query_type == "specific_person" and filters.get("name"):
    person_name = filters["name"][0]
    
    if filter_info.get("has_person_resume"):
        # 找到了该人员的简历，但没有匹配的属性
        if filters.get("certificates"):
            answer = f"{person_name}没有{certificates[0]}。"
        elif filters.get("skills"):
            answer = f"{person_name}没有{skills[0]}技能。"
    else:
        # 根本没有找到该人员的简历
        answer = f"我无法找到关于{person_name}的相关信息。"
```

**示例**：
- 问题："陈某有西语证书吗？"
- 情况1：找到陈某的简历，但没有西语证书 → 回答："陈某没有西语证书。"
- 情况2：没找到陈某的简历 → 回答："我无法找到关于陈某的相关信息。"

#### 5.2 过滤信息反馈

系统会记录过滤过程的详细信息，用于调试和优化。

**filter_info结构**：
```python
{
    "has_person_resume": True,  # 是否找到了指定人员的简历
    "filter_reasons": {         # 过滤原因统计
        "resume_id_123": "证书不匹配: 需要 西语证书，未找到匹配的同义词",
        "resume_id_124": "年龄不满足: 25 <= 20"
    },
    "filtered_count": 2         # 过滤掉的文档数量
}
```

---

**第三步完成** ✅

---

## 第四步：技术实现细节

### 1. ChromaDB集成

#### 1.1 ChromaDB配置

**初始化配置**：
```python
from chromadb.config import Settings

chroma_client = chromadb.PersistentClient(
    path=settings.CHROMA_PERSIST_DIRECTORY,  # 持久化目录
    settings=Settings(anonymized_telemetry=False)  # 禁用遥测
)
```

**集合管理**：
```python
# 获取或创建集合
collection = chroma_client.get_or_create_collection(
    name="resume_knowledge_base",
    metadata={"description": "简历知识库"}
)
```

#### 1.2 数据存储结构

**文档存储**：
```python
collection.add(
    embeddings=embeddings,      # 向量列表
    documents=texts,            # 文本列表
    metadatas=metadatas,         # 元数据列表
    ids=ids                      # ID列表
)
```

**元数据结构**：
```python
metadata = {
    "resume_id": 123,           # 简历ID（关联关系数据库）
    "title": "简历标题",        # 简历标题
    "filename": "resume.pdf",   # 文件名
    "chunk_id": 0               # 块ID（同一简历的不同片段）
}
```

**ID格式**：`resume_{resume_id}_chunk_{chunk_id}`

#### 1.3 查询操作

**语义查询**：
```python
results = collection.query(
    query_embeddings=[query_embedding],  # 查询向量
    n_results=limit,                     # 返回数量
    where=where_clause                   # 可选：过滤条件
)
```

**精确查询**（通过resume_id）：
```python
results = collection.get(
    where={"resume_id": resume_id},  # 过滤条件
    limit=limit
)
```

**查询结果结构**：
```python
{
    "ids": [["id1", "id2", ...]],
    "documents": [["doc1", "doc2", ...]],
    "metadatas": [[{...}, {...}, ...]],
    "distances": [[0.1, 0.2, ...]]  # 距离（越小越相似）
}
```

#### 1.4 索引删除

**删除特定简历的索引**：
```python
# 1. 查找相关文档
results = collection.get(where={"resume_id": resume_id})

# 2. 删除文档
if results['ids']:
    collection.delete(ids=results['ids'])
```

### 2. LangChain集成

#### 2.1 LangChainManager设计

**单例模式**：使用单例模式管理LangChain组件，避免重复初始化。

**组件缓存**：
```python
class LangChainManager:
    def __init__(self):
        self._embeddings = None          # Embeddings模型缓存
        self._chat_models = {}          # Chat模型缓存（支持多个模型）
        self._text_splitter = None       # 文本分割器缓存
        self._prompts = {}              # Prompt模板缓存
```

#### 2.2 Embeddings模型

**模型配置**：
```python
embeddings = OpenAIEmbeddings(
    model="Qwen/Qwen3-Embedding-8B",     # 嵌入模型
    api_key=settings.SILICONFLOW_API_KEY,
    base_url=settings.SILICONFLOW_BASE_URL
)
```

**使用方式**：
```python
# 单个查询向量化
query_embedding = embeddings_model.embed_query(query)

# 批量文档向量化
embeddings = embeddings_model.embed_documents(texts)
```

**特点**：
- 支持中文语义理解
- 向量维度：根据模型而定
- 自动处理API调用和错误重试

#### 2.3 Chat模型

**模型配置**：
```python
chat_model = ChatOpenAI(
    model="Qwen/Qwen3-8B",               # 聊天模型
    api_key=settings.SILICONFLOW_API_KEY,
    base_url=settings.SILICONFLOW_BASE_URL,
    temperature=0.1                      # 低温度，保证稳定性
)
```

**使用方式**：
```python
# 单次调用
response = chat_model.invoke(prompt)

# 流式调用
for chunk in chat_model.stream(prompt):
    yield chunk.content
```

**Prompt模板**：
```python
# RAG回答提示
prompt = ChatPromptTemplate.from_template("""
你是一个专业的简历知识库助手。请基于以下上下文回答问题。

上下文：
{context}

问题：{question}

要求：
1. 只基于上下文回答，不要编造信息
2. 如果上下文中没有相关信息，明确说明
3. 回答要准确、简洁
""")
```

#### 2.4 文本分割器

**配置**：
```python
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,          # 块大小（字符数）
    chunk_overlap=200,        # 重叠大小（字符数）
    length_function=len,      # 长度计算函数
)
```

**分割策略**：
1. 优先按段落分割（`\n\n`）
2. 其次按句子分割（`.`、`!`、`?`）
3. 最后按字符分割
4. 保持重叠区域，确保上下文连续性

**使用方式**：
```python
documents = text_splitter.create_documents([text])
# 返回 Document 对象列表
```

### 3. 配置管理

#### 3.1 配置类设计

使用Pydantic Settings进行配置管理：

```python
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # 向量数据库配置
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default="./chroma_db",
        description="ChromaDB持久化目录"
    )
    
    # LLM配置
    SILICONFLOW_API_KEY: str = Field(
        default="",
        description="SiliconFlow API密钥"
    )
    SILICONFLOW_BASE_URL: str = Field(
        default="https://api.siliconflow.cn/v1",
        description="SiliconFlow API基础URL"
    )
    
    # 文本分割配置
    CHUNK_SIZE: int = Field(default=1000, description="文本块大小")
    CHUNK_OVERLAP: int = Field(default=200, description="文本块重叠大小")
    
    class Config:
        env_file = ".env"  # 从.env文件加载配置
        case_sensitive = True
```

#### 3.2 环境变量配置

**`.env`文件示例**：
```env
# LLM配置
SILICONFLOW_API_KEY=your-api-key-here
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1

# 向量数据库配置
CHROMA_PERSIST_DIRECTORY=./chroma_db

# 文本分割配置
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

**配置优先级**：
1. 环境变量
2. `.env`文件
3. 默认值

### 4. 错误处理与日志

#### 4.1 错误处理策略

**分层错误处理**：
```python
try:
    # 业务逻辑
    result = rag_service.semantic_search(query)
except Exception as e:
    logger.error(f"语义搜索失败: {str(e)}", exc_info=True)
    return []  # 返回空列表，不中断流程
```

**关键操作的错误处理**：
- **向量化失败**：记录错误，返回空结果
- **LLM调用失败**：记录错误，返回默认回答
- **数据库操作失败**：记录错误，抛出异常（需要上层处理）

#### 4.2 日志配置

**日志级别**：
- `INFO`：正常操作日志
- `DEBUG`：详细调试信息
- `WARNING`：警告信息
- `ERROR`：错误信息（包含堆栈跟踪）

**日志格式**：
```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
```

**关键日志点**：
- 服务初始化
- 检索操作开始/结束
- 意图提取结果
- 文档过滤统计
- LLM调用
- 错误发生

### 5. 性能优化技术

#### 5.1 缓存机制

**模型实例缓存**：
```python
# LangChainManager中的缓存
self._embeddings = None  # 单例模式
self._chat_models = {}  # 按模型名称缓存
```

**缓存策略**：
- Embeddings模型：全局单例
- Chat模型：按模型名称和参数缓存
- TextSplitter：全局单例

#### 5.2 异步处理

**异步索引**：
```python
async def index_resume(resume_id: int, db: Session):
    # 异步处理，不阻塞主线程
    await asyncio.sleep(0)  # 让出控制权
    # ... 索引逻辑
```

**后台任务**：
```python
# FastAPI后台任务
@app.post("/resume/upload")
async def upload_resume(background_tasks: BackgroundTasks):
    # 立即返回响应
    # 在后台处理文件
    background_tasks.add_task(process_resume_async, resume_id)
```

#### 5.3 批量操作

**批量索引**：
```python
async def index_all_resumes(db: Session):
    resumes = db.query(Resume).filter(...).all()
    for resume in resumes:
        await index_resume(resume.id, db)
        # 可以添加延迟，避免API限流
```

**批量向量化**：
```python
# 一次性向量化多个文档，比逐个向量化更高效
embeddings = embeddings_model.embed_documents(texts)
```

### 6. 扩展性设计

#### 6.1 服务扩展

**添加新服务**：
```python
# 1. 在 app/services/ 目录下创建新服务
class NewService:
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
    
    def new_method(self):
        # 使用现有服务
        pass

# 2. 在MultiTurnRAGService中集成
class MultiTurnRAGService:
    def __init__(self, new_service: NewService = None):
        self.new_service = new_service or NewService()
```

#### 6.2 检索策略扩展

**添加新的检索方法**：
```python
class RAGService:
    def new_search_method(self, query: str, limit: int):
        # 实现新的检索逻辑
        pass

# 在MultiTurnRAGService中使用
if query_type == "new_type":
    documents = rag_service.new_search_method(query, limit)
```

#### 6.3 意图类型扩展

**添加新的意图类型**：
```python
# 1. 在IntentProcessor中扩展
def extract_query_intent(self, question: str):
    # 在LLM提示中添加新意图类型说明
    prompt = """
    意图类型：
    - specific_person: 特定人员查询
    - attribute_filter: 属性筛选
    - new_intent_type: 新意图类型  # 新增
    ...
    """
    
# 2. 在MultiTurnRAGService中处理
if query_type == "new_intent_type":
    # 处理新意图类型的逻辑
    pass
```

#### 6.4 过滤条件扩展

**添加新的过滤条件**：
```python
class DocumentProcessor:
    def filter_and_format_documents(self, documents, question, query_intent):
        # ... 现有过滤逻辑
        
        # 添加新的过滤条件
        if filters.get("new_filter"):
            # 实现新的过滤逻辑
            if not self.check_new_filter(content, filters["new_filter"]):
                should_include = False
```

### 7. 最佳实践

#### 7.1 代码组织

**目录结构**：
```
app/
├── services/          # 业务逻辑层
│   ├── rag_service.py
│   ├── knowledge_service.py
│   └── ...
├── models/           # 数据模型层
├── api/              # API层
└── core/             # 核心配置
```

**依赖注入**：
```python
# 使用依赖注入，便于测试和扩展
def __init__(self, rag_service: RAGService = None):
    self.rag_service = rag_service or RAGService()
```

#### 7.2 错误处理

**优雅降级**：
```python
try:
    documents = rag_service.semantic_search(query)
except Exception as e:
    logger.error(f"语义搜索失败: {e}")
    # 降级到关键词搜索
    documents = rag_service.keyword_search(query)
```

#### 7.3 测试策略

**单元测试**：
- 测试各个服务的核心方法
- 使用Mock对象隔离外部依赖

**集成测试**：
- 测试完整的检索流程
- 测试意图识别和文档过滤

**性能测试**：
- 测试检索响应时间
- 测试并发处理能力

---

**第四步完成** ✅

---

## 第五步：性能优化与扩展性

### 1. 性能优化策略

#### 1.1 检索性能优化

**向量检索优化**：
- **索引优化**：ChromaDB自动维护向量索引，支持快速相似度搜索
- **批量查询**：对于多个查询，可以批量处理，减少网络开销
- **结果缓存**：对常见查询结果进行缓存（需要实现缓存层）

**检索数量优化**：
```python
# 根据问题类型动态调整检索数量
def determine_search_limit(question: str) -> int:
    if "给我有" in question and "的简历" in question:
        return 20  # 全面检索
    else:
        return 5   # 精确检索
```

**混合搜索优化**：
- 并行执行语义搜索和关键词搜索
- 使用线程池或异步处理提高并发性能

#### 1.2 LLM调用优化

**Prompt优化**：
- 精简Prompt内容，减少Token消耗
- 使用模板化Prompt，避免重复构建
- 限制上下文长度，避免超出模型限制

**流式响应**：
```python
# 流式生成，减少用户等待时间
def stream_answer_with_context(self, question: str, ...):
    for chunk in chain.stream({"question": question, "context": context}):
        yield chunk.content  # 实时返回，无需等待完整响应
```

**批量处理**：
- 对于批量操作（如批量索引），添加延迟避免API限流
- 使用异步处理，提高吞吐量

#### 1.3 数据库优化

**关系数据库优化**：
- 为常用查询字段添加索引（如`name`、`content_hash`）
- 使用连接池管理数据库连接
- 优化查询语句，避免N+1查询问题

**向量数据库优化**：
- ChromaDB使用持久化存储，避免重复索引
- 定期清理无效索引
- 监控向量数据库大小和性能

#### 1.4 内存优化

**模型实例管理**：
- 使用单例模式，避免重复加载模型
- 按需加载模型，减少内存占用
- 对于不常用的模型，考虑延迟加载

**文档处理优化**：
- 流式处理大文档，避免一次性加载到内存
- 及时释放不需要的文档对象

### 2. 扩展性设计

#### 2.1 水平扩展

**无状态服务设计**：
- 服务层不保存状态，所有状态存储在数据库中
- 支持多实例部署，通过负载均衡分发请求

**数据库分离**：
- 关系数据库和向量数据库可以独立扩展
- 支持读写分离，提高查询性能

**缓存层**：
```python
# 可以添加Redis等缓存层
import redis

class CacheService:
    def __init__(self):
        self.redis_client = redis.Redis(host='localhost', port=6379)
    
    def get_cached_result(self, query: str):
        return self.redis_client.get(f"query:{hash(query)}")
    
    def cache_result(self, query: str, result):
        self.redis_client.setex(
            f"query:{hash(query)}", 
            3600,  # 1小时过期
            json.dumps(result)
        )
```

#### 2.2 垂直扩展

**服务拆分**：
- 可以将检索服务和生成服务拆分到不同服务器
- 检索服务可以部署多个实例，处理高并发查询
- 生成服务可以部署GPU服务器，加速LLM推理

**异步处理**：
```python
# 使用消息队列处理异步任务
from celery import Celery

celery_app = Celery('tasks', broker='redis://localhost:6379')

@celery_app.task
def process_resume_async(resume_id: int):
    # 异步处理简历索引
    knowledge_service.index_resume(resume_id, db)
```

#### 2.3 插件化架构

**检索策略插件化**：
```python
class SearchStrategy(ABC):
    @abstractmethod
    def search(self, query: str, limit: int) -> List[Dict]:
        pass

class SemanticSearchStrategy(SearchStrategy):
    def search(self, query: str, limit: int):
        # 语义搜索实现
        pass

class KeywordSearchStrategy(SearchStrategy):
    def search(self, query: str, limit: int):
        # 关键词搜索实现
        pass

# 策略注册
class RAGService:
    def __init__(self):
        self.strategies = {
            "semantic": SemanticSearchStrategy(),
            "keyword": KeywordSearchStrategy(),
        }
    
    def search(self, query: str, strategy: str, limit: int):
        return self.strategies[strategy].search(query, limit)
```

**过滤器插件化**：
```python
class DocumentFilter(ABC):
    @abstractmethod
    def filter(self, doc: Dict, filters: Dict) -> bool:
        pass

class NameFilter(DocumentFilter):
    def filter(self, doc: Dict, filters: Dict) -> bool:
        # 姓名过滤逻辑
        pass

# 过滤器链
class DocumentProcessor:
    def __init__(self):
        self.filters = [
            NameFilter(),
            AgeFilter(),
            CertificateFilter(),
            # ... 可以动态添加
        ]
```

### 3. 监控与指标

#### 3.1 关键指标

**性能指标**：
- 检索响应时间（P50, P95, P99）
- LLM调用延迟
- 数据库查询时间
- 向量检索时间

**业务指标**：
- 每日查询数量
- 查询成功率
- 平均检索文档数量
- 意图识别准确率

**资源指标**：
- CPU使用率
- 内存使用率
- 数据库连接数
- API调用次数和限流情况

#### 3.2 日志监控

**结构化日志**：
```python
import structlog

logger = structlog.get_logger()

logger.info(
    "检索完成",
    query=query,
    search_type=search_type,
    result_count=len(documents),
    duration_ms=duration
)
```

**关键日志点**：
- 服务启动/停止
- 检索操作（开始、结束、结果数量）
- 错误发生（包含堆栈跟踪）
- 性能瓶颈（慢查询、超时）

#### 3.3 告警机制

**告警规则**：
- 检索响应时间超过阈值（如>5秒）
- 错误率超过阈值（如>5%）
- API调用失败率过高
- 数据库连接池耗尽

**告警通知**：
- 邮件通知
- 企业微信/钉钉通知
- 短信通知（紧急情况）

### 4. 部署建议

#### 4.1 开发环境

**配置**：
- 使用SQLite作为关系数据库（简单快速）
- ChromaDB使用本地文件存储
- 单实例部署

**特点**：
- 快速启动
- 易于调试
- 适合开发和测试

#### 4.2 生产环境

**推荐配置**：
- **关系数据库**：PostgreSQL（支持高并发、事务）
- **向量数据库**：ChromaDB（持久化存储）
- **应用服务器**：多实例部署，使用Nginx负载均衡
- **缓存**：Redis（可选，用于查询结果缓存）

**部署架构**：
```
                    ┌─────────────┐
                    │   Nginx      │
                    │ (负载均衡)    │
                    └──────┬───────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────▼─────┐      ┌─────▼─────┐      ┌─────▼─────┐
   │  App 1   │      │  App 2    │      │  App 3    │
   └────┬─────┘      └─────┬─────┘      └─────┬─────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────▼─────┐      ┌─────▼─────┐      ┌─────▼─────┐
   │PostgreSQL │      │ ChromaDB  │      │  Redis    │
   │          │      │           │      │ (可选)    │
   └──────────┘      └───────────┘      └───────────┘
```

#### 4.3 Docker部署

**Dockerfile示例**：
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY . .

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**docker-compose.yml示例**：
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/resume_mate
      - CHROMA_PERSIST_DIRECTORY=/data/chroma_db
    volumes:
      - ./chroma_db:/data/chroma_db
    depends_on:
      - db
  
  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=resume_mate
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

### 5. 最佳实践总结

#### 5.1 架构设计原则

1. **分层架构**：API层、服务层、数据层清晰分离
2. **服务解耦**：各服务独立，通过接口交互
3. **依赖注入**：便于测试和扩展
4. **错误处理**：优雅降级，不中断流程
5. **日志记录**：关键操作都有日志

#### 5.2 性能优化原则

1. **缓存优先**：对频繁访问的数据进行缓存
2. **异步处理**：耗时操作使用异步处理
3. **批量操作**：减少网络和数据库调用次数
4. **动态调整**：根据场景动态调整参数
5. **监控告警**：及时发现性能问题

#### 5.3 扩展性原则

1. **插件化设计**：核心功能插件化，便于扩展
2. **配置驱动**：通过配置控制行为，减少代码修改
3. **接口抽象**：使用接口定义契约，便于替换实现
4. **水平扩展**：支持多实例部署
5. **版本兼容**：保持向后兼容，平滑升级

### 6. 未来改进方向

#### 6.1 功能增强

- **多模态支持**：支持图片、表格等非文本内容
- **实时更新**：支持实时索引更新，无需重建
- **个性化推荐**：基于用户历史查询推荐相关内容
- **多语言支持**：支持多语言查询和回答

#### 6.2 性能提升

- **向量索引优化**：使用更高效的向量索引算法（如HNSW）
- **分布式检索**：支持分布式向量检索
- **模型优化**：使用更小的模型或模型量化
- **缓存策略**：实现更智能的缓存策略

#### 6.3 用户体验

- **交互式查询**：支持多轮对话，逐步细化查询
- **结果可视化**：可视化展示检索结果和来源
- **查询建议**：提供查询建议和自动补全
- **反馈机制**：收集用户反馈，持续优化

---

## 总结

本文档详细介绍了RAG知识库系统的完整架构，包括：

1. **架构设计**：分层架构、核心组件、设计理念
2. **数据流程**：索引流程、检索流程、策略选择
3. **意图处理**：意图识别、文档过滤、同义词扩展
4. **技术实现**：ChromaDB集成、LangChain集成、配置管理
5. **性能优化**：优化策略、扩展性设计、监控告警

该系统采用模块化设计，具有良好的扩展性和可维护性。通过合理的架构设计和性能优化，能够支持大规模简历知识库的智能查询和问答。

**文档完成** ✅

---

*最后更新时间：2024年12月*
