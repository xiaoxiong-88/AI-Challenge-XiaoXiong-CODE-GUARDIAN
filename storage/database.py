from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config.settings import settings

Base = declarative_base()


class ReviewRecord(Base):
    """审查记录表"""
    __tablename__ = "review_records"

    id = Column(Integer, primary_key=True)
    repo_name = Column(String(255))
    pr_number = Column(Integer)
    pr_title = Column(String(500))
    pr_url = Column(String(500))
    diff_hash = Column(String(64))
    findings_count = Column(Integer)
    report = Column(Text)
    review_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Feedback(Base):
    """用户反馈表"""
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True)
    review_id = Column(Integer)
    finding_id = Column(String(100))
    feedback_type = Column(String(50))  # "accept", "reject", "unclear"
    comment = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# 创建引擎和会话
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """初始化数据库"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
