#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清空数据库脚本
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.core.database import SessionLocal, engine
from app.models.resume import Resume
from sqlalchemy import text

def clear_database():
    """清空数据库中的所有数据"""
    print("开始清空数据库...")
    
    # 创建数据库会话
    db = SessionLocal()
    
    try:
        # 获取所有表名
        result = db.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))
        tables = [row[0] for row in result.fetchall()]
        
        print(f"找到以下表: {tables}")
        
        # 清空每个表
        for table in tables:
            if table:  # 确保表名不为空
                print(f"清空表: {table}")
                db.execute(text(f"DELETE FROM {table}"))
        
        # 提交事务
        db.commit()
        print("数据库清空完成！")
        
        # 显示清空后的记录数
        for table in tables:
            if table:
                result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.fetchone()[0]
                print(f"表 {table} 记录数: {count}")
        
    except Exception as e:
        print(f"清空数据库时出错: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    clear_database()