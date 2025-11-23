#!/usr/bin/env python3
"""
SQLite数据库初始化脚本
用于创建Code-Guardian项目所需的数据库表
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from storage.database import init_db, engine, ReviewRecord, Feedback
from config.settings import settings

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('db_init.log')
        ]
    )
    return logging.getLogger(__name__)

def init_database():
    """初始化数据库"""
    logger = setup_logging()
    
    try:
        # 检查数据库URL
        db_url = settings.DATABASE_URL
        logger.info(f"使用数据库URL: {db_url}")
        
        if db_url.startswith('sqlite:///'):
            # 解析SQLite数据库文件路径
            db_file = db_url.replace('sqlite:///', '')
            db_path = Path(db_file)
            
            # 创建数据目录（如果不存在）
            db_path.parent.mkdir(parents=True, exist_ok=True)
            logger.info(f"数据库文件路径: {db_path.absolute()}")
            
            # 检查数据库文件是否已存在
            if db_path.exists():
                logger.info(f"数据库文件已存在: {db_file}")
            else:
                logger.info(f"将创建新的数据库文件: {db_file}")
        
        # 初始化数据库表
        logger.info("正在初始化数据库表...")
        init_db()
        
        # 验证表是否创建成功
        from sqlalchemy import text
        with engine.connect() as conn:
            # 检查表是否存在
            result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table';"))
            tables = [row[0] for row in result.fetchall()]
            
            logger.info("数据库表创建成功！")
            logger.info("已创建的表:")
            for table in tables:
                logger.info(f"  - {table}")
            
            # 显示表结构信息
            logger.info("\n表结构信息:")
            for table_name in tables:
                result = conn.execute(text(f"PRAGMA table_info({table_name})"))
                columns = result.fetchall()
                logger.info(f"\n表 {table_name} 的字段:")
                for col in columns:
                    logger.info(f"  {col[1]} {col[2]} {'PRIMARY KEY' if col[5] else ''}")
        
        logger.info("数据库初始化完成！")
        
        # 创建一些示例数据（可选）
        create_sample_data(logger)
        
        return True
        
    except Exception as e:
        logger.error(f"数据库初始化失败: {str(e)}")
        return False

def create_sample_data(logger):
    """创建示例数据"""
    try:
        from storage.database import SessionLocal
        
        logger.info("创建示例数据...")
        
        with SessionLocal() as db:
            # 检查是否已有数据
            existing_records = db.query(ReviewRecord).count()
            if existing_records > 0:
                logger.info(f"数据库中已有 {existing_records} 条记录，跳过示例数据创建")
                return
            
            # 创建示例审查记录
            sample_record = ReviewRecord(
                repo_name="example-repo",
                pr_number=1,
                pr_title="示例Pull Request",
                pr_url="https://github.com/example/repo/pull/1",
                diff_hash="abc123",
                findings_count=3,
                report="这是一个示例报告",
                review_data={"status": "completed", "agents": ["security", "logic"]}
            )
            
            db.add(sample_record)
            db.commit()
            
            logger.info("示例数据创建完成")
            
    except Exception as e:
        logger.warning(f"创建示例数据失败（这是正常的）: {str(e)}")

def main():
    """主函数"""
    print("=" * 60)
    print("Code-Guardian 数据库初始化脚本")
    print("=" * 60)
    
    success = init_database()
    
    if success:
        print("\n✅ 数据库初始化成功！")
        print(f"\n现在您可以使用以下命令连接到数据库:")
        if settings.DATABASE_URL.startswith('sqlite://'):
            db_file = settings.DATABASE_URL.replace('sqlite:///', '')
            print(f"sqlite3 {db_file}")
        print("\n数据库表结构:")
        print("- review_records: 审查记录表")
        print("- feedbacks: 用户反馈表")
    else:
        print("\n❌ 数据库初始化失败！")
        print("请检查日志文件 db_init.log 了解详细信息")
        sys.exit(1)

if __name__ == "__main__":
    main()