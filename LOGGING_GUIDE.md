# 日志系统使用指南

## 概述

本项目使用统一的日志管理系统，将日志功能封装在 `backend/app/core/logger.py` 中，提供结构化的日志记录功能。

## 日志配置

### 日志级别
- `DEBUG`: 详细的调试信息
- `INFO`: 一般信息记录
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

### 日志输出
1. **控制台输出**: 所有日志都会输出到控制台
2. **文件输出**: 
   - `logs/app_YYYYMMDD.log`: 所有日志记录
   - `logs/error_YYYYMMDD.log`: 仅错误日志

## 使用方法

### 1. 基本日志记录器

```python
from app.core.logger import get_api_logger, get_service_logger, get_database_logger

# 获取不同类型的日志记录器
api_logger = get_api_logger()        # API相关日志
service_logger = get_service_logger() # 服务层日志
db_logger = get_database_logger()     # 数据库日志
```

### 2. 专用日志函数

#### 请求日志
```python
from app.core.logger import log_request, log_response

# 记录请求开始
log_request(logger, "POST", "/api/resumes/upload", {"title": "测试简历"})

# 记录响应
log_response(logger, 200, {"id": 1, "title": "测试简历"})
```

#### 上传请求日志（直接在API中实现）
```python
# 在API函数中直接记录
logger.info("=== 简历上传请求开始 ===")
logger.info(f"收到上传请求 - 文件名: {file.filename}")
logger.info(f"收到上传请求 - 文件大小: {file.size} bytes")
logger.info(f"收到上传请求 - 文件类型: {file.content_type}")
logger.info(f"收到上传请求 - 简历标题: {title}")
```

#### 文件验证日志（直接在API中实现）
```python
# 在API函数中直接记录
logger.info(f"文件扩展名: {file_ext}")
logger.info(f"允许的扩展名: {allowed_extensions}")
logger.info(f"文件大小检查 - 当前: {file_size} bytes, 限制: {max_size} bytes")
```

#### 数据库操作日志（直接在API中实现）
```python
# 在API函数中直接记录
logger.info(f"数据库操作 - 创建简历记录")
logger.info(f"操作数据: {resume_data.model_dump()}")
```

#### 文件操作日志（直接在API中实现）
```python
# 在API函数中直接记录
logger.info(f"文件操作 - 准备保存文件: {file_path}")
logger.info(f"文件操作 - 文件保存成功: {file_path}")
```

#### 处理过程日志（直接在API中实现）
```python
# 在API函数中直接记录
logger.info(f"开始异步处理文件内容 - 简历ID: {resume_id}, 文件路径: {file_path}")
# ... 处理逻辑 ...
logger.info(f"文件内容处理完成 - 简历ID: {resume_id}")
```

#### 错误日志
```python
from app.core.logger import log_error

try:
    # 一些操作
    pass
except Exception as e:
    log_error(logger, e, "简历上传")
```

#### 清理操作日志（直接在API中实现）
```python
# 在API函数中直接记录
logger.info(f"清理已上传的文件: {file_path}")
```

## 日志格式

### 控制台输出格式
```
2024-09-24 15:30:45 - api - INFO - === 简历上传请求开始 ===
2024-09-24 15:30:45 - api - INFO - 收到上传请求 - 文件名: resume.pdf
2024-09-24 15:30:45 - api - INFO - 收到上传请求 - 文件大小: 1024000 bytes
```

### 文件输出格式
与控制台格式相同，但会保存到对应的日志文件中。

## 日志文件管理

### 文件位置
- 日志目录: `backend/logs/`
- 应用日志: `logs/app_YYYYMMDD.log`
- 错误日志: `logs/error_YYYYMMDD.log`

### 日志轮转
- 按日期自动创建新的日志文件
- 建议定期清理旧的日志文件

## 最佳实践

### 1. 日志级别使用
- **DEBUG**: 详细的调试信息，生产环境通常不启用
- **INFO**: 重要的业务流程记录
- **WARNING**: 潜在问题，但不影响功能
- **ERROR**: 错误情况，需要关注
- **CRITICAL**: 严重错误，需要立即处理

### 2. 日志内容
- 包含足够的上下文信息
- 避免记录敏感信息（如密码、API密钥）
- 使用结构化的日志格式

### 3. 性能考虑
- 避免在循环中记录大量日志
- 使用适当的日志级别
- 考虑日志文件的大小和轮转

## 示例用法

### API接口日志记录
```python
@router.post("/upload")
async def upload_resume(file: UploadFile, title: str, db: Session):
    logger = get_api_logger()
    try:
        # 直接记录请求参数
        logger.info("=== 简历上传请求开始 ===")
        logger.info(f"收到上传请求 - 文件名: {file.filename}")
        logger.info(f"收到上传请求 - 文件大小: {file.size} bytes")
        logger.info(f"收到上传请求 - 文件类型: {file.content_type}")
        logger.info(f"收到上传请求 - 简历标题: {title}")
        
        # ... 处理逻辑 ...
        logger.info("=== 简历上传请求完成 ===")
        return result
    except Exception as e:
        log_error(logger, e, "简历上传")
        raise
```

### 服务层日志记录
```python
class ResumeService:
    def __init__(self, db):
        self.logger = get_service_logger()
    
    def create_resume(self, data):
        # 直接记录数据库操作
        self.logger.info(f"数据库操作 - 创建简历")
        self.logger.info(f"操作数据: {data.model_dump()}")
        # ... 数据库操作 ...
        self.logger.info(f"简历创建成功 - ID: {resume.id}")
```

这个日志系统提供了统一的、结构化的日志记录功能，便于调试、监控和问题排查。