import pytest
import os
import sys
import tempfile
from unittest.mock import Mock, patch
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app import app
from storage.database import init_db, get_db
from config.settings import settings

# 测试数据库配置
@pytest.fixture(scope="session")
def test_db_url():
    """测试数据库URL"""
    # 使用内存SQLite进行测试
    return "sqlite:///:memory:"

@pytest.fixture(scope="session")
def test_engine(test_db_url):
    """测试数据库引擎"""
    engine = create_engine(
        test_db_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    return engine

@pytest.fixture(scope="session")
def test_db_session(test_engine):
    """测试数据库会话"""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    db = TestingSessionLocal()
    yield db
    db.close()

@pytest.fixture(scope="session")
def setup_test_database(test_engine):
    """设置测试数据库"""
    # 初始化数据库表结构
    from storage.database import Base
    Base.metadata.create_all(bind=test_engine)
    yield
    # 清理数据库表结构
    Base.metadata.drop_all(bind=test_engine)

@pytest.fixture
def test_client():
    """测试客户端"""
    with TestClient(app) as client:
        yield client

@pytest.fixture
def mock_github_service():
    """模拟GitHub服务"""
    with patch('services.github_service.GithubService') as mock:
        service = Mock()
        service.get_pr_info.return_value = {
            'title': 'Test PR',
            'body': 'Test PR description',
            'state': 'open',
            'user': 'testuser',
            'html_url': 'https://github.com/test/repo/pull/1',
            'created_at': '2024-01-01T00:00:00Z',
            'updated_at': '2024-01-01T00:00:00Z',
            'files': [
                {
                    'filename': 'test.py',
                    'status': 'modified',
                    'additions': 10,
                    'deletions': 5,
                    'changes': 15
                }
            ],
            'diff': 'diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1,3 +1,3 @@\n-def old_func():\n-    pass\n+def new_func():\n+    return "test"'
        }
        service.get_pr_diff.return_value = 'diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1,3 +1,3 @@\n-def old_func():\n-    pass\n+def new_func():\n+    return "test"'
        mock.return_value = service
        yield service

@pytest.fixture
def mock_llm_service():
    """模拟LLM服务"""
    with patch('services.llm_service.LLMService') as mock:
        service = Mock()
        service.generate_response.return_value = "Mock LLM response"
        service.analyze_code.return_value = {
            'analysis': 'Mock analysis result',
            'suggestions': ['Suggestion 1', 'Suggestion 2'],
            'score': 0.85
        }
        mock.return_value = service
        yield service

@pytest.fixture
def mock_vectordb_service():
    """模拟向量数据库服务"""
    with patch('services.vectordb_service.VectorDBService') as mock:
        service = Mock()
        service.search_similar.return_value = [
            {'content': 'Similar code 1', 'score': 0.9},
            {'content': 'Similar code 2', 'score': 0.8}
        ]
        service.add_document.return_value = True
        mock.return_value = service
        yield service

@pytest.fixture
def sample_pr_data():
    """示例PR数据"""
    return {
        'repo_name': 'test/repo',
        'pr_number': 123,
        'pr_title': 'Test Feature',
        'pr_description': 'This is a test PR',
        'diff': 'diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1,3 +1,3 @@\n-def old_func():\n-    pass\n+def new_func():\n+    return "test"'
    }

@pytest.fixture
def sample_code_diff():
    """示例代码差异"""
    return '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,5 +1,5 @@
 def old_function():
-    return "old"
+    return "new"
 
 class TestClass:
-    pass
+    def __init__(self):
+        self.value = "test"
'''

@pytest.fixture
def sample_security_issues():
    """示例安全问题"""
    return [
        {
            'severity': 'high',
            'type': 'sql_injection',
            'description': 'Potential SQL injection vulnerability',
            'line': 10,
            'suggestion': 'Use parameterized queries'
        },
        {
            'severity': 'medium',
            'type': 'hardcoded_secret',
            'description': 'Hardcoded API key detected',
            'line': 15,
            'suggestion': 'Move to environment variables'
        }
    ]

@pytest.fixture
def sample_logic_issues():
    """示例逻辑问题"""
    return [
        {
            'type': 'logic_error',
            'description': 'Infinite loop detected',
            'line': 20,
            'suggestion': 'Add exit condition to loop'
        },
        {
            'type': 'performance_issue',
            'description': 'Inefficient algorithm with O(n²) complexity',
            'line': 25,
            'suggestion': 'Use more efficient algorithm'
        }
    ]

@pytest.fixture
def sample_static_issues():
    """示例静态分析问题"""
    return [
        {
            'type': 'syntax_error',
            'description': 'Missing colon in function definition',
            'line': 5,
            'suggestion': 'Add colon after function signature'
        },
        {
            'type': 'import_error',
            'description': 'Unused import detected',
            'line': 2,
            'suggestion': 'Remove unused import'
        }
    ]

@pytest.fixture
def temp_directory():
    """临时目录"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir

@pytest.fixture
def test_env_vars():
    """测试环境变量"""
    old_env = os.environ.copy()
    
    # 设置测试环境变量
    os.environ.update({
        'DEBUG': 'true',
        'LOG_LEVEL': 'DEBUG',
        'GITHUB_TOKEN': 'test_github_token',
        'ZHIPU_API_KEY': 'test_zhipu_key',
        'DATABASE_URL': 'sqlite:///:memory:',
        'VECTORDB_TYPE': 'chroma',
        'MAX_DIFF_SIZE': '50000',
        'REVIEW_TIMEOUT': '60'
    })
    
    yield
    
    # 恢复原始环境变量
    os.environ.clear()
    os.environ.update(old_env)

# 异步测试事件循环
@pytest.fixture(scope="session")
def event_loop():
    """异步测试事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

# 标记集成测试
def pytest_configure(config):
    """配置pytest标记"""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "e2e: mark test as end-to-end test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )