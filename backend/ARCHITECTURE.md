# Resume Mate 后端架构文档

## 📋 目录

- [架构概述](#架构概述)
- [技术栈](#技术栈)
- [目录结构](#目录结构)
- [核心模块](#核心模块)
- [数据流](#数据流)
- [API设计](#api设计)
- [数据模型](#数据模型)
- [服务层设计](#服务层设计)
- [设计模式](#设计模式)
- [依赖关系](#依赖关系)
- [扩展性设计](#扩展性设计)

---

## 架构概述

Resume Mate 后端采用**分层架构**和**服务化设计**，主要特点：

- **分层架构**：API层 → 服务层 → 数据层
- **服务化设计**：功能模块化，职责清晰
- **依赖注入**：服务间通过依赖注入解耦
- **异步处理**：支持异步操作和流式响应
- **RAG架构**：基于检索增强生成（RAG）的智能问答系统

### 架构图

```
┌─────────────────────────────────────────────────────────┐
│                      FastAPI 应用层                      │
│  (main.py) - 路由注册、中间件、生命周期管理              │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                      API 路由层                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │ resume   │ │  chat    │ │  search  │ │   boss   │  │
│  │  .py     │ │  .py     │ │  .py     │ │  .py     │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                      服务层                              │
│  ┌──────────────────────────────────────────────────┐   │
│  │  MultiTurnRAGService (主协调器)                  │   │
│  │  ├── RAGService (检索服务)                      │   │
│  │  ├── IntentProcessor (意图处理)                 │   │
│  │  ├── DocumentProcessor (文档处理)               │   │
│  │  └── BOSSIntentService (BOSS意图)               │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │ Chat     │ │ Resume   │ │ Knowledge│ │ BOSS     │  │
│  │ Service  │ │ Service  │ │ Service  │ │ Service  │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                      数据层                              │
│  ┌──────────────┐  ┌──────────────┐                   │
│  │  SQLAlchemy  │  │   ChromaDB    │                   │
│  │  (关系数据库)│  │  (向量数据库) │                   │
│  └──────────────┘  └──────────────┘                   │
└─────────────────────────────────────────────────────────┘
```

---

## 技术栈

### 核心框架
- **FastAPI 0.115.6** - 现代、快速的Web框架，支持异步和自动API文档
- **SQLAlchemy 2.0.23** - ORM框架，支持多种数据库
- **Pydantic 2.x** - 数据验证和序列化

### LLM和向量数据库
- **LangChain 0.3.27** - LLM应用开发框架
- **ChromaDB 1.0.20+** - 向量数据库，用于语义搜索
- **SiliconFlow API** - LLM和Embedding服务

### 文档处理
- **PyPDF2 3.0.1** - PDF处理
- **python-docx 0.8.11** - Word文档处理
- **aiofiles 23.2.1** - 异步文件操作

### 任务调度
- **APScheduler 3.10.0+** - 任务调度器

### 其他工具
- **httpx 0.27.0+** - HTTP客户端
- **python-dotenv 1.0.0** - 环境变量管理

---

## 目录结构

```
backend/
├── app/                          # 应用主目录
│   ├── api/                      # API路由层
│   │   ├── resume.py            # 简历管理API
│   │   ├── chat.py              # 智能问答API
│   │   ├── search.py            # 搜索API
│   │   ├── knowledge_base.py    # 知识库API
│   │   └── boss.py              # BOSS招聘API
│   │
│   ├── core/                     # 核心配置
│   │   ├── config.py            # 应用配置（Pydantic Settings）
│   │   ├── database.py          # 数据库配置（SQLAlchemy）
│   │   └── logger.py            # 日志配置
│   │
│   ├── models/                   # 数据模型
│   │   ├── resume.py            # 简历模型（SQLAlchemy）
│   │   ├── chat.py              # 对话模型（SQLAlchemy）
│   │   ├── boss.py              # BOSS模型（SQLAlchemy）
│   │   └── schemas.py           # Pydantic模式（API验证）
│   │
│   ├── services/                 # 业务逻辑层
│   │   ├── chat_service.py              # 对话服务（会话管理）
│   │   ├── multi_turn_rag_service.py   # 多轮对话RAG服务（主协调器）
│   │   ├── rag_service.py              # RAG检索服务
│   │   ├── intent_processor.py          # 意图处理器
│   │   ├── document_processor.py       # 文档处理器
│   │   ├── boss_intent_service.py      # BOSS意图服务
│   │   ├── boss_service.py             # BOSS操作服务
│   │   ├── boss_report_service.py      # BOSS报告服务
│   │   ├── resume_service.py           # 简历服务
│   │   ├── knowledge_service.py        # 知识库服务
│   │   ├── file_processor.py          # 文件处理服务
│   │   ├── langchain_manager.py       # LangChain管理器
│   │   ├── ai_extractor.py            # AI信息提取
│   │   └── search_service.py          # 搜索服务
│   │
│   ├── tasks/                    # 任务调度
│   │   ├── scheduler.py          # 任务调度器
│   │   └── boss_tasks.py        # BOSS任务
│   │
│   └── utils/                    # 工具函数
│       ├── pdf.py               # PDF处理工具
│       └── helpers.py           # 辅助函数
│
├── main.py                       # 应用入口
├── requirements.txt             # Python依赖
├── env.example                   # 环境变量示例
└── Dockerfile                    # Docker配置
```

---

## 核心模块

### 1. API层 (`app/api/`)

**职责**：处理HTTP请求，参数验证，调用服务层

#### 主要路由模块

- **`resume.py`** - 简历管理
  - `POST /api/resumes/upload` - 上传简历
  - `GET /api/resumes` - 获取简历列表
  - `GET /api/resumes/{id}` - 获取简历详情
  - `DELETE /api/resumes/{id}` - 删除简历

- **`chat.py`** - 智能问答
  - `POST /api/chat/sessions` - 创建会话
  - `GET /api/chat/sessions` - 获取会话列表
  - `POST /api/chat/sessions/{id}/messages` - 发送消息
  - `POST /api/chat/sessions/{id}/stream` - 流式发送消息

- **`search.py`** - 搜索
  - `POST /api/search/semantic` - 语义搜索
  - `POST /api/search/keyword` - 关键词搜索
  - `POST /api/search/hybrid` - 混合搜索

- **`knowledge_base.py`** - 知识库
  - `POST /api/knowledge/index/{resume_id}` - 建立索引
  - `POST /api/knowledge/index-all` - 批量建立索引
  - `DELETE /api/knowledge/index/{resume_id}` - 删除索引

- **`boss.py`** - BOSS招聘
  - `GET /api/boss/resumes` - 获取BOSS简历列表
  - `GET /api/boss/reports/daily` - 获取每日报告
  - `POST /api/boss/reports/generate` - 生成报告

### 2. 服务层 (`app/services/`)

**职责**：业务逻辑实现，数据处理，外部服务调用

#### 核心服务

##### `MultiTurnRAGService` - 多轮对话RAG服务（主协调器）

**职责**：协调RAG检索、意图识别、文档处理、BOSS意图分析

**主要方法**：
- `answer_with_context()` - 单跳检索回答
- `stream_answer_with_context()` - 流式单跳检索回答
- `answer_with_multi_hop()` - 多跳检索回答
- `stream_answer_with_multi_hop()` - 流式多跳检索回答
- `answer_with_mcp()` - BOSS操作回答
- `stream_answer_with_mcp()` - 流式BOSS操作回答

**依赖关系**：
- `RAGService` - 检索服务
- `IntentProcessor` - 意图处理器
- `DocumentProcessor` - 文档处理器
- `BOSSIntentService` - BOSS意图服务

##### `RAGService` - RAG检索服务

**职责**：向量检索、语义搜索、关键词搜索、混合搜索

**主要方法**：
- `semantic_search()` - 语义搜索
- `keyword_search()` - 关键词搜索（支持关键词扩展）
- `hybrid_search()` - 混合搜索
- `multi_hop_search()` - 多跳检索
- `search_by_resume_id()` - 通过resume_id精确查询

**技术实现**：
- 使用ChromaDB进行向量检索
- 使用LangChain的Embeddings生成向量
- 支持关键词扩展（同义词、相关词）

##### `IntentProcessor` - 意图处理器

**职责**：查询意图提取、多跳判断、搜索限制确定

**主要方法**：
- `extract_query_intent()` - 提取查询意图（使用LLM）
- `needs_multi_hop()` - 判断是否需要多跳检索
- `determine_search_limit()` - 确定搜索数量限制
- `extract_name_from_question()` - 从问题中提取姓名
- `extract_name_from_chat_history()` - 从对话历史中提取姓名

**意图类型**：
- `specific_person` - 特定人员查询
- `attribute_filter` - 属性筛选查询
- `general` - 一般查询

##### `DocumentProcessor` - 文档处理器

**职责**：文档过滤、去重、内容提取、格式化

**主要方法**：
- `filter_and_format_documents()` - 过滤并格式化文档
- `deduplicate_documents()` - 文档去重
- `expand_certificate_synonyms()` - 扩展证书同义词
- `extract_age_from_content()` - 提取年龄
- `extract_cities_from_content()` - 提取城市
- `extract_salary_from_content()` - 提取薪资
- `extract_skills_from_content()` - 提取技能
- `extract_certificates_from_content()` - 提取证书

##### `BOSSIntentService` - BOSS意图服务

**职责**：分析BOSS操作意图，生成BOSS指令

**主要方法**：
- `analyze_boss_intent()` - 分析BOSS操作意图
- `answer_with_mcp()` - 生成BOSS操作回答
- `stream_answer_with_mcp()` - 流式生成BOSS操作回答

##### `ChatService` - 对话服务

**职责**：会话管理、消息管理

**主要方法**：
- `create_session()` - 创建会话
- `get_sessions()` - 获取会话列表
- `get_session()` - 获取特定会话
- `delete_session()` - 删除会话
- `add_message()` - 添加消息
- `get_chat_history()` - 获取对话历史

##### `ResumeService` - 简历服务

**职责**：简历CRUD操作

**主要方法**：
- `create_resume()` - 创建简历
- `get_resume()` - 获取简历
- `get_resumes()` - 获取简历列表
- `update_resume()` - 更新简历
- `delete_resume()` - 删除简历
- `get_resume_by_content_hash()` - 通过内容哈希获取简历（去重）

##### `KnowledgeService` - 知识库服务

**职责**：向量索引管理

**主要方法**：
- `index_resume()` - 为简历建立向量索引
- `index_all_resumes()` - 批量建立索引
- `remove_resume_index()` - 删除索引

##### `FileProcessor` - 文件处理服务

**职责**：文件解析、内容提取、信息提取

**主要方法**：
- `process_resume_async()` - 异步处理简历文件
- `_extract_text()` - 提取文本内容
- `_extract_pdf_text()` - 提取PDF文本（支持OCR）
- `_extract_docx_text()` - 提取DOCX文本

##### `LangChainManager` - LangChain管理器

**职责**：管理LangChain组件（LLM、Embeddings、Prompts）

**主要方法**：
- `get_chat_model()` - 获取聊天模型
- `get_embeddings()` - 获取嵌入模型
- `get_text_splitter()` - 获取文本分割器
- `get_rag_answer_prompt()` - 获取RAG回答提示模板
- `extract_resume_info()` - 提取简历信息

### 3. 数据模型层 (`app/models/`)

#### SQLAlchemy模型 (`resume.py`, `chat.py`, `boss.py`)

**职责**：定义数据库表结构

**主要模型**：
- `Resume` - 简历表
- `ChatSession` - 对话会话表
- `ChatMessage` - 对话消息表
- `BOSSResume` - BOSS简历表
- `BOSSInteraction` - BOSS互动表
- `BOSSDailyReport` - BOSS每日报告表

#### Pydantic模式 (`schemas.py`)

**职责**：API请求/响应验证和序列化

**主要模式**：
- `ResumeCreate`, `ResumeUpdate`, `ResumeResponse`
- `ChatSessionCreate`, `ChatSessionResponse`
- `ChatMessageRequest`, `ChatMessageResponse`
- `BOSSSearchRequest`, `BOSSSearchResponse`
- `BOSSDailyReportResponse`

### 4. 核心配置 (`app/core/`)

#### `config.py` - 应用配置

**职责**：统一管理应用配置

**配置项**：
- 应用配置（APP_NAME, APP_VERSION, DEBUG, SECRET_KEY）
- 数据库配置（DATABASE_URL）
- SiliconFlow API配置（SILICONFLOW_API_KEY, SILICONFLOW_BASE_URL）
- 文件上传配置（UPLOAD_DIR, MAX_FILE_SIZE, ALLOWED_EXTENSIONS）
- 向量数据库配置（CHROMA_PERSIST_DIRECTORY）
- 服务器配置（HOST, PORT, RELOAD）
- 日志配置（LOG_DIR, LOG_LEVEL）

**特点**：
- 使用Pydantic Settings，支持环境变量和.env文件
- 字段验证和默认值
- 类型安全

#### `database.py` - 数据库配置

**职责**：数据库连接和会话管理

**主要功能**：
- 创建SQLAlchemy引擎
- 创建会话工厂
- 提供`get_db()`依赖注入函数

#### `logger.py` - 日志配置

**职责**：统一日志配置

**主要功能**：
- `setup_logger()` - 设置日志记录器
- `get_api_logger()` - 获取API日志记录器
- `get_service_logger()` - 获取服务日志记录器
- 支持控制台和文件输出
- 支持按日期轮转日志

### 5. 任务调度 (`app/tasks/`)

#### `scheduler.py` - 任务调度器

**职责**：管理定时任务

**主要功能**：
- 使用APScheduler管理定时任务
- 在应用启动时启动调度器
- 在应用关闭时停止调度器

#### `boss_tasks.py` - BOSS任务

**职责**：BOSS相关的定时任务

**主要任务**：
- 定时生成BOSS每日报告
- 定时同步BOSS数据

---

## 数据流

### 1. 智能问答流程

```
用户问题
    │
    ▼
FastAPI路由 (chat.py)
    │
    ▼
ChatService (会话管理)
    │
    ▼
MultiTurnRAGService (主协调器)
    │
    ├─→ IntentProcessor.extract_query_intent() (意图提取)
    │
    ├─→ IntentProcessor.needs_multi_hop() (多跳判断)
    │
    ├─→ RAGService (检索)
    │   ├─→ semantic_search() (语义搜索)
    │   ├─→ keyword_search() (关键词搜索)
    │   └─→ hybrid_search() (混合搜索)
    │
    ├─→ DocumentProcessor.filter_and_format_documents() (文档过滤)
    │
    └─→ LangChainManager.get_chat_model() (生成回答)
    │
    ▼
返回回答
```

### 2. 简历上传流程

```
文件上传
    │
    ▼
FastAPI路由 (resume.py)
    │
    ├─→ 计算内容哈希
    ├─→ 检查重复（ResumeService.get_resume_by_content_hash()）
    ├─→ 创建简历记录（ResumeService.create_resume()）
    └─→ 后台任务（FileProcessor.process_resume_async()）
        │
        ├─→ 提取文本内容
        ├─→ AI提取关键信息（AIExtractor.extract_resume_info()）
        ├─→ 更新简历记录
        └─→ 建立向量索引（KnowledgeService.index_resume()）
```

### 3. 检索流程（单跳）

```
查询问题
    │
    ▼
提取查询意图 (IntentProcessor.extract_query_intent())
    │
    ├─→ specific_person → 从数据库查询resume_id → ChromaDB精确查询
    ├─→ attribute_filter → 关键词检索
    └─→ general → 混合搜索
    │
    ▼
文档过滤 (DocumentProcessor.filter_and_format_documents())
    │
    ├─→ 姓名过滤
    ├─→ 年龄过滤
    ├─→ 城市过滤
    ├─→ 技能过滤
    ├─→ 证书过滤
    └─→ 薪资过滤
    │
    ▼
生成回答 (LangChainManager.get_chat_model())
    │
    ▼
返回结果
```

### 4. 检索流程（多跳）

```
查询问题
    │
    ▼
提取查询意图
    │
    ▼
判断为多跳查询
    │
    ▼
RAGService.multi_hop_search()
    │
    ├─→ 第一跳：检索初始结果
    ├─→ LLM生成下一跳查询
    ├─→ 第二跳：基于第一跳结果检索
    └─→ 合并结果
    │
    ▼
文档过滤和格式化
    │
    ▼
生成回答
    │
    ▼
返回结果
```

---

## API设计

### RESTful API规范

- **资源命名**：使用复数形式（`/api/resumes`, `/api/sessions`）
- **HTTP方法**：
  - `GET` - 查询资源
  - `POST` - 创建资源
  - `PUT/PATCH` - 更新资源
  - `DELETE` - 删除资源
- **状态码**：
  - `200` - 成功
  - `201` - 创建成功
  - `400` - 请求错误
  - `404` - 资源不存在
  - `500` - 服务器错误

### 流式响应

支持Server-Sent Events (SSE)流式响应：

```python
@router.post("/sessions/{session_id}/stream")
async def stream_message(...):
    def generate():
        for chunk in multi_turn_rag.stream_answer_with_context(...):
            yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")
```

### 错误处理

- 使用FastAPI的`HTTPException`处理错误
- 统一错误响应格式
- 记录详细错误日志

---

## 数据模型

### 关系数据库（SQLite/PostgreSQL/MySQL）

#### Resume（简历表）
- `id` - 主键
- `title` - 简历标题
- `filename` - 文件名
- `file_path` - 文件路径
- `content` - 简历文本内容
- `content_hash` - 内容哈希（用于去重）
- `name`, `email`, `phone` - 关键信息
- `education`, `experience`, `skills` - 详细信息
- `processing_status` - 处理状态
- `is_indexed` - 是否已建立索引
- `created_at`, `updated_at` - 时间戳

#### ChatSession（对话会话表）
- `id` - 主键（UUID）
- `user_id` - 用户ID
- `title` - 会话标题
- `description` - 会话描述
- `is_active` - 是否活跃
- `created_at`, `updated_at` - 时间戳

#### ChatMessage（对话消息表）
- `id` - 主键（UUID）
- `session_id` - 会话ID（外键）
- `role` - 角色（user/assistant）
- `content` - 消息内容
- `sources` - 来源信息（JSON）
- `created_at` - 创建时间

#### BOSSResume（BOSS简历表）
- `id` - 主键
- `boss_resume_id` - BOSS简历ID
- `candidate_name` - 候选人姓名
- `position` - 职位
- `boss_url` - BOSS URL
- `raw_data` - 原始数据（JSON）
- `resume_id` - 关联的系统简历ID
- `sync_status` - 同步状态
- `created_at`, `updated_at` - 时间戳

#### BOSSInteraction（BOSS互动表）
- `id` - 主键
- `boss_resume_id` - BOSS简历ID（外键）
- `interaction_type` - 互动类型（search/view/message/reply）
- `content` - 互动内容
- `ai_decision` - AI决策
- `executed_at` - 执行时间

#### BOSSDailyReport（BOSS每日报告表）
- `id` - 主键
- `report_date` - 报告日期
- `total_resumes` - 简历总数
- `total_interactions` - 互动总数
- `total_messages` - 消息总数
- `total_replies` - 回复总数
- `summary` - 总结
- `insights` - 洞察
- `recommendations` - 建议
- `report_content` - 报告内容（JSON）
- `created_at` - 创建时间

### 向量数据库（ChromaDB）

#### resume_knowledge_base（简历知识库集合）

**文档结构**：
- `documents` - 文档内容（简历片段）
- `metadatas` - 元数据
  - `resume_id` - 简历ID
  - `title` - 简历标题
  - `filename` - 文件名
  - `chunk_id` - 片段ID
- `ids` - 文档ID（格式：`resume_{resume_id}_chunk_{chunk_id}`）
- `embeddings` - 向量嵌入（384维）

---

## 服务层设计

### 服务职责划分

#### 1. 协调服务
- **MultiTurnRAGService** - 协调RAG相关服务

#### 2. 核心服务
- **RAGService** - 检索服务
- **IntentProcessor** - 意图处理
- **DocumentProcessor** - 文档处理
- **LangChainManager** - LLM管理

#### 3. 业务服务
- **ChatService** - 对话管理
- **ResumeService** - 简历管理
- **KnowledgeService** - 知识库管理
- **FileProcessor** - 文件处理

#### 4. 集成服务
- **BOSSIntentService** - BOSS意图分析
- **BOSSReportService** - BOSS报告生成
- **BOSSService** - BOSS操作（已废弃，改为前端执行）

### 依赖注入

服务间通过构造函数注入依赖：

```python
class MultiTurnRAGService:
    def __init__(
        self,
        rag_service: RAGService = None,
        intent_processor: IntentProcessor = None,
        document_processor: DocumentProcessor = None,
        boss_intent_service: BOSSIntentService = None
    ):
        self.rag_service = rag_service or RAGService()
        self.intent_processor = intent_processor or IntentProcessor()
        # ...
```

### 服务生命周期

- **单例模式**：大部分服务使用单例模式
- **懒加载**：服务在首次使用时初始化
- **资源管理**：数据库连接、文件句柄等资源自动管理

---

## 设计模式

### 1. 分层架构模式
- **API层** - 处理HTTP请求
- **服务层** - 业务逻辑
- **数据层** - 数据访问

### 2. 依赖注入模式
- 服务间通过构造函数注入依赖
- 支持可选依赖（默认创建实例）

### 3. 策略模式
- 不同的检索策略（语义、关键词、混合）
- 不同的意图处理策略

### 4. 模板方法模式
- LangChain的Prompt模板
- 统一的文档处理流程

### 5. 工厂模式
- LangChainManager创建LLM和Embeddings实例
- 数据库会话工厂

### 6. 观察者模式
- 任务调度器监听任务执行

---

## 依赖关系

### 服务依赖图

```
MultiTurnRAGService
    ├── RAGService
    │   └── LangChainManager
    ├── IntentProcessor
    │   └── LangChainManager
    ├── DocumentProcessor
    │   ├── RAGService
    │   └── IntentProcessor
    └── BOSSIntentService
        └── LangChainManager

ChatService
    └── (数据库)

ResumeService
    └── (数据库)

KnowledgeService
    ├── LangChainManager
    └── (数据库)

FileProcessor
    └── AIExtractor
        └── LangChainManager
```

### 外部依赖

- **SiliconFlow API** - LLM和Embedding服务
- **ChromaDB** - 向量数据库
- **SQLite/PostgreSQL/MySQL** - 关系数据库

---

## 扩展性设计

### 1. 数据库扩展

支持多种数据库：
- SQLite（开发环境）
- PostgreSQL（生产环境推荐）
- MySQL（生产环境可选）

通过`DATABASE_URL`配置切换。

### 2. 服务扩展

- **新增服务**：在`app/services/`目录下创建新服务
- **服务注册**：在API层或协调服务中注册
- **依赖注入**：通过构造函数注入

### 3. API扩展

- **新增路由**：在`app/api/`目录下创建新路由文件
- **注册路由**：在`main.py`中注册
- **统一错误处理**：使用FastAPI的异常处理

### 4. 检索策略扩展

- **新增检索方法**：在`RAGService`中添加新方法
- **策略选择**：在`MultiTurnRAGService`中根据意图选择策略

### 5. 意图类型扩展

- **新增意图类型**：在`IntentProcessor.extract_query_intent()`中扩展
- **处理逻辑**：在`MultiTurnRAGService`中添加对应处理逻辑

---

## 性能优化

### 1. 缓存机制
- LLM模型实例缓存（LangChainManager）
- 向量数据库连接复用

### 2. 异步处理
- 文件处理使用异步任务（BackgroundTasks）
- 支持流式响应，减少等待时间

### 3. 数据库优化
- 使用索引（content_hash, resume_id等）
- 查询优化（分页、限制结果数量）

### 4. 向量检索优化
- 动态调整检索数量（根据查询类型）
- 关键词扩展提高召回率
- 混合搜索平衡准确性和召回率

---

## 安全考虑

### 1. 输入验证
- 使用Pydantic进行请求验证
- 文件类型和大小限制
- SQL注入防护（SQLAlchemy ORM）

### 2. 文件安全
- 文件类型白名单
- 文件大小限制
- 内容哈希去重

### 3. API安全
- CORS配置（生产环境建议限制域名）
- 错误信息不暴露敏感信息
- 日志脱敏（个人信息）

### 4. 数据安全
- 数据库连接加密（生产环境）
- 敏感配置通过环境变量管理
- 日志文件不包含敏感信息

---

## 部署架构

### 开发环境
- 单进程运行（uvicorn）
- SQLite数据库
- 本地文件存储

### 生产环境
- 多进程/多线程（uvicorn workers）
- PostgreSQL/MySQL数据库
- 对象存储（可选）
- 反向代理（Nginx）
- 容器化部署（Docker）

---

## 监控和日志

### 日志系统
- 分级日志（DEBUG, INFO, WARNING, ERROR, CRITICAL）
- 文件日志（按日期轮转）
- 控制台日志
- 结构化日志（JSON格式，可选）

### 健康检查
- `/health` 端点
- 数据库连接检查
- 外部服务检查（可选）

---

## 未来规划

### 短期
- [ ] 性能监控和优化
- [ ] 缓存机制完善
- [ ] API限流和熔断

### 中期
- [ ] 微服务拆分（可选）
- [ ] 消息队列集成
- [ ] 分布式缓存（Redis）

### 长期
- [ ] 多租户支持
- [ ] 插件系统
- [ ] 工作流引擎

---

## 更新日志

- 2025-12-08: 创建架构文档

