# SQLite 数据库使用指南

## 数据库文件位置
- **文件名**: `test.db`
- **位置**: 项目根目录 `/Users/xionghy/PycharmProjects/PythonProject/Code-Guardian/test.db`

## 连接到数据库

### 方式1: 使用命令行工具
```bash
# 在项目根目录下
sqlite3 test.db
```

### 方式2: 在项目中使用SQLAlchemy
```python
from storage.database import SessionLocal, ReviewRecord, Feedback

# 获取数据库会话
db = SessionLocal()
try:
    # 执行数据库操作
    records = db.query(ReviewRecord).all()
    # ...
finally:
    db.close()
```

## 数据库表结构

### review_records (审查记录表)
| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INTEGER | 主键 |
| repo_name | VARCHAR(255) | 仓库名称 |
| pr_number | INTEGER | Pull Request编号 |
| pr_title | VARCHAR(500) | PR标题 |
| pr_url | VARCHAR(500) | PR链接 |
| diff_hash | VARCHAR(64) | 代码差异哈希值 |
| findings_count | INTEGER | 发现问题数量 |
| report | TEXT | 审查报告 |
| review_data | JSON | 审查数据 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### feedbacks (用户反馈表)
| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INTEGER | 主键 |
| review_id | INTEGER | 关联的审查记录ID |
| finding_id | VARCHAR(100) | 发现项ID |
| feedback_type | VARCHAR(50) | 反馈类型 (accept/reject/unclear) |
| comment | TEXT | 反馈内容 |
| created_at | DATETIME | 创建时间 |

## 常用SQL命令

### 基本查询
```sql
-- 查看所有表
.tables

-- 查看表结构
.schema review_records
.schema feedbacks

-- 查询所有审查记录
SELECT * FROM review_records;

-- 查询最近的10条记录
SELECT * FROM review_records ORDER BY created_at DESC LIMIT 10;

-- 按仓库名称查询
SELECT * FROM review_records WHERE repo_name = 'example-repo';
```

### 数据分析
```sql
-- 统计每个仓库的审查次数
SELECT repo_name, COUNT(*) as review_count 
FROM review_records 
GROUP BY repo_name;

-- 统计发现问题的平均数量
SELECT AVG(findings_count) as avg_findings 
FROM review_records;

-- 查询特定时间段的记录
SELECT * FROM review_records 
WHERE created_at BETWEEN '2025-01-01' AND '2025-12-31';
```

## Python操作示例

### 查询记录
```python
from storage.database import SessionLocal, ReviewRecord

def get_recent_reviews(limit=10):
    with SessionLocal() as db:
        reviews = db.query(ReviewRecord)\
                    .order_by(ReviewRecord.created_at.desc())\
                    .limit(limit)\
                    .all()
        return reviews
```

### 添加记录
```python
from storage.database import SessionLocal, ReviewRecord
from datetime import datetime

def add_review_record(repo_name, pr_number, pr_title, pr_url, findings_count, report):
    with SessionLocal() as db:
        record = ReviewRecord(
            repo_name=repo_name,
            pr_number=pr_number,
            pr_title=pr_title,
            pr_url=pr_url,
            findings_count=findings_count,
            report=report,
            review_data={"status": "completed"}
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
```

### 添加反馈
```python
from storage.database import SessionLocal, Feedback

def add_feedback(review_id, finding_id, feedback_type, comment):
    with SessionLocal() as db:
        feedback = Feedback(
            review_id=review_id,
            finding_id=finding_id,
            feedback_type=feedback_type,
            comment=comment
        )
        db.add(feedback)
        db.commit()
        return feedback
```

## 数据库维护

### 备份数据库
```bash
# 备份到新文件
sqlite3 test.db ".backup test_backup.db"

# 或者使用SQL导出
sqlite3 test.db ".dump" > test_backup.sql
```

### 恢复数据库
```bash
# 从备份文件恢复
sqlite3 test_backup.db ".backup test.db"

# 或者从SQL文件恢复
sqlite3 test.db < test_backup.sql
```

### 优化数据库
```sql
-- 在SQLite命令行中
VACUUM;

-- 分析统计信息
ANALYZE;
```

## 当前数据库状态

### 已创建的表
- ✅ `review_records` - 审查记录表
- ✅ `feedbacks` - 用户反馈表

### 示例数据
数据库中已包含一条示例审查记录，您可以通过以下命令查看：
```sql
SELECT * FROM review_records WHERE repo_name = 'example-repo';
```

## 注意事项

1. **不要手动修改数据库文件** - 最好通过SQLAlchemy ORM进行操作
2. **定期备份数据** - 重要数据请定期备份
3. **并发访问** - SQLite支持并发读取，但写入操作会锁定数据库
4. **日志记录** - 所有数据库操作都会记录在应用日志中

## 故障排除

### 常见问题
1. **数据库文件锁定** - 确保没有其他进程正在写入数据库
2. **权限问题** - 确保对数据库文件有读写权限
3. **连接失败** - 检查数据库文件路径是否正确

### 重新初始化数据库
如果需要重新初始化数据库：
```bash
# 删除现有数据库文件
rm test.db

# 运行初始化脚本
conda activate code-guardian
python scripts/init_sqlite_db.py