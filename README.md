# Resume Mate - 智能简历管理系统

一个基于BS架构的智能简历管理应用，后端使用Python+LangChain，前端使用React。支持简历管理、智能问答、语义搜索、BOSS直聘集成等功能。

## ✨ 功能特性

### 📄 简历管理
- **简历上传**：支持PDF、DOC、DOCX、TXT格式
- **自动解析**：自动提取姓名、邮箱、电话、教育经历、工作经历、技能等关键信息
- **内容去重**：基于内容哈希自动检测并去重重复简历
- **批量管理**：支持批量查看、编辑、删除简历
- **状态跟踪**：实时跟踪简历处理状态和索引状态

### 🧠 智能问答
- **自然语言查询**：支持自然语言提问，如"给我有西语证书的简历"、"赵馨雨有西语证书吗"
- **意图识别**：智能识别查询意图（特定人员查询、属性筛选、一般查询）
- **多跳检索**：支持复杂多跳查询，如"有西语证书的人中，谁的年龄最小"
- **代词解析**：支持对话历史中的代词解析，如"他有西语证书吗"中的"他"
- **流式回答**：实时流式返回回答，提升用户体验

### 🔍 智能搜索
- **语义搜索**：基于向量相似度的语义搜索
- **关键词搜索**：支持关键词扩展和精确匹配
- **混合搜索**：结合语义和关键词的混合搜索策略
- **多维度过滤**：支持按姓名、年龄、城市、技能、证书、薪资等维度过滤

### 📊 知识库管理
- **向量索引**：基于ChromaDB的向量索引，支持快速检索
- **自动索引**：简历上传后自动建立向量索引
- **批量索引**：支持批量建立索引
- **索引管理**：支持查看索引状态、重建索引等

### 🎯 BOSS直聘集成
- **浏览器插件**：Chrome扩展插件，支持在BOSS直聘页面操作
- **简历同步**：自动同步BOSS直聘上的简历到系统
- **智能操作**：支持搜索候选人、获取简历、发送消息、回复消息等
- **操作报告**：记录所有BOSS操作，生成操作报告

## 🛠️ 技术栈

### 后端
- **Python 3.8+**
- **FastAPI** - 现代、快速的Web框架
- **LangChain** - LLM应用开发框架
- **SQLAlchemy** - ORM框架
- **ChromaDB** - 向量数据库，用于语义搜索
- **SiliconFlow API** - LLM和Embedding服务
- **Pydantic** - 数据验证
- **APScheduler** - 任务调度

### 前端
- **React 18** - UI框架
- **TypeScript** - 类型安全
- **Ant Design 6.0** - UI组件库
- **Axios** - HTTP客户端
- **React Router** - 路由管理

### 浏览器插件
- **TypeScript** - 类型安全
- **React** - UI框架
- **Webpack** - 构建工具
- **Chrome Extension API** - 浏览器扩展API

## 📁 项目结构

```
resume_mate/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── api/               # API路由
│   │   │   ├── resume.py     # 简历管理API
│   │   │   ├── chat.py       # 智能问答API
│   │   │   ├── search.py     # 搜索API
│   │   │   ├── knowledge_base.py  # 知识库API
│   │   │   └── boss.py       # BOSS集成API
│   │   ├── core/              # 核心配置
│   │   │   ├── config.py     # 应用配置
│   │   │   ├── database.py   # 数据库配置
│   │   │   └── logger.py     # 日志配置
│   │   ├── models/            # 数据模型
│   │   │   ├── resume.py     # 简历模型
│   │   │   ├── chat.py       # 对话模型
│   │   │   ├── boss.py       # BOSS模型
│   │   │   └── schemas.py    # Pydantic模式
│   │   ├── services/          # 业务逻辑
│   │   │   ├── rag_service.py           # RAG检索服务
│   │   │   ├── multi_turn_rag_service.py # 多轮对话RAG服务
│   │   │   ├── intent_processor.py     # 意图处理器
│   │   │   ├── document_processor.py    # 文档处理器
│   │   │   ├── boss_intent_service.py   # BOSS意图服务
│   │   │   ├── boss_service.py          # BOSS操作服务
│   │   │   ├── chat_service.py          # 对话服务
│   │   │   ├── resume_service.py        # 简历服务
│   │   │   ├── knowledge_service.py     # 知识库服务
│   │   │   ├── file_processor.py       # 文件处理服务
│   │   │   └── langchain_manager.py    # LangChain管理器
│   │   ├── tasks/             # 任务调度
│   │   │   ├── scheduler.py   # 任务调度器
│   │   │   └── boss_tasks.py  # BOSS任务
│   │   └── utils/             # 工具函数
│   │       ├── pdf.py         # PDF处理工具
│   │       └── helpers.py     # 辅助函数
│   ├── requirements.txt       # Python依赖
│   ├── main.py               # 应用入口
│   ├── env.example           # 环境变量示例
│   └── scripts/              # 脚本工具
│       ├── clear_database.py # 清空数据库
│       └── test_mcp_api.py   # MCP API测试
├── frontend/                  # 前端代码
│   ├── src/
│   │   ├── components/        # React组件
│   │   │   ├── AppHeader.tsx  # 应用头部
│   │   │   ├── AppSider.tsx   # 应用侧边栏
│   │   │   └── BossIntegration/ # BOSS集成组件
│   │   ├── pages/             # 页面组件
│   │   │   ├── HomePage.tsx   # 首页
│   │   │   ├── ResumeList.tsx # 简历列表
│   │   │   ├── ResumeDetail.tsx # 简历详情
│   │   │   ├── ChatPage.tsx   # 智能问答
│   │   │   ├── SearchPage.tsx # 搜索页面
│   │   │   ├── KnowledgeBase.tsx # 知识库
│   │   │   └── BOSSReportPage.tsx # BOSS报告
│   │   ├── services/          # API服务
│   │   │   ├── api.ts         # API客户端
│   │   │   └── bossPluginAPI.ts # BOSS插件API
│   │   └── utils/             # 工具函数
│   │       └── bossInstructionParser.ts # BOSS指令解析
│   ├── package.json          # Node.js依赖
│   └── public/               # 静态资源
├── boss-plugin/              # BOSS浏览器插件
│   ├── src/
│   │   ├── content-script.ts # 内容脚本
│   │   ├── background.ts     # 后台服务
│   │   ├── popup.tsx         # 弹窗界面
│   │   └── controllers/       # 控制器
│   ├── manifest.json         # 扩展配置
│   └── package.json          # 依赖配置
├── docker-compose.yml        # Docker编排
└── README.md                 # 项目文档
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- Node.js 16+
- SQLite 3（或PostgreSQL/MySQL）
- ChromaDB（自动安装）

### 1. 克隆项目

```bash
git clone <repository-url>
cd resume_mate
```

### 2. 后端配置

```bash
cd backend

# 安装Python依赖
pip install -r requirements.txt

# 配置环境变量
cp env.example .env
# 编辑 .env 文件，配置 SILICONFLOW_API_KEY 等

# 启动后端服务
python main.py
```

后端服务默认运行在 `http://localhost:7880`

### 3. 前端配置

```bash
cd frontend

# 安装Node.js依赖
npm install

# 启动开发服务器
npm start
```

前端服务默认运行在 `http://localhost:3000`

### 4. BOSS插件配置（可选）

```bash
cd boss-plugin

# 安装依赖
npm install

# 构建插件
npm run build

# 在Chrome浏览器中加载插件
# 1. 打开 chrome://extensions/
# 2. 开启"开发者模式"
# 3. 点击"加载已解压的扩展程序"
# 4. 选择 boss-plugin/dist 目录
```

## ⚙️ 环境配置

### 后端环境变量

复制 `backend/env.example` 为 `backend/.env`，并配置以下变量：

```env
# 数据库配置
DATABASE_URL=sqlite:///./resume_mate.db

# SiliconFlow API配置
SILICONFLOW_API_KEY=sk-your_siliconflow_api_key_here
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1

# 应用配置
APP_NAME=Resume Mate
APP_VERSION=1.0.0
DEBUG=True
SECRET_KEY=your-secret-key-here

# 文件上传配置
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=10485760  # 10MB

# 向量数据库配置
CHROMA_PERSIST_DIRECTORY=./chroma_db
```

### 前端环境变量（可选）

复制 `frontend/env.example` 为 `frontend/.env`，配置API地址等。

## 📚 API文档

启动后端服务后，访问以下地址查看API文档：

- **Swagger UI**: `http://localhost:7880/docs`
- **ReDoc**: `http://localhost:7880/redoc`

## 🔧 核心功能说明

### 智能问答

系统支持多种查询方式：

1. **特定人员查询**：`"赵雨有西语证书吗"`
2. **属性筛选**：`"给我有西语证书的简历的个人信息"`
3. **多跳查询**：`"有西语证书的人中，谁的年龄最小"`
4. **代词解析**：先问"给我高某的个人信息"，再问"他有西语证书吗"

### 检索策略

- **语义搜索**：基于向量相似度，理解查询意图
- **关键词搜索**：支持关键词扩展，提高匹配率
- **混合搜索**：结合语义和关键词，平衡准确性和召回率
- **精确匹配**：对于特定人员查询，支持通过数据库精确匹配

### 文档处理

- **PDF处理**：支持纯文本提取和OCR识别
- **DOC/DOCX处理**：支持Word文档解析
- **自动提取**：使用LLM自动提取关键信息
- **内容去重**：基于内容哈希自动去重

## 📝 开发说明

### 代码规范

- 后端使用 `black` 进行代码格式化
- 前端使用 `ESLint` 进行代码检查
- 遵循PEP 8和TypeScript最佳实践

### 日志管理

- 日志文件存储在 `backend/logs/` 目录
- 支持按日期轮转日志
- 生产环境建议配置日志脱敏

### 数据库迁移

```bash
# 使用Alembic进行数据库迁移
cd backend
alembic upgrade head
```

## 🔒 隐私和安全

- 日志文件包含个人信息，已添加到 `.gitignore`
- 上传的文件包含个人信息，已添加到 `.gitignore`
- 建议在生产环境中对日志进行脱敏处理
- 数据库文件包含敏感信息，请妥善保管

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

MIT License

## 🙏 致谢

- [LangChain](https://www.langchain.com/) - LLM应用开发框架
- [ChromaDB](https://www.trychroma.com/) - 向量数据库
- [SiliconFlow](https://siliconflow.cn/) - LLM和Embedding服务
- [Ant Design](https://ant.design/) - React UI组件库
