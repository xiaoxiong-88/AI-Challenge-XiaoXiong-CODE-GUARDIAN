import pytest
from unittest.mock import Mock, patch, AsyncMock
import tempfile
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from storage.database import init_db, get_db, Base, ReviewSession, ReviewResult
from config.settings import settings


class TestDatabase:
    """测试数据库功能"""
    
    def test_database_initialization(self, test_engine, setup_test_database):
        """测试数据库初始化"""
        # 数据库应该已经初始化完成
        assert setup_test_database is not None
        
        # 验证表结构
        with test_engine.connect() as conn:
            # 检查ReviewSession表
            result = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='review_sessions';")
            assert result.fetchone() is not None
            
            # 检查ReviewResult表
            result = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='review_results';")
            assert result.fetchone() is not None
    
    def test_get_db_session(self, test_engine):
        """测试获取数据库会话"""
        # 创建测试会话工厂
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
        
        # 模拟get_db函数
        def mock_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()
        
        # 测试会话生成
        db_gen = mock_get_db()
        db = next(db_gen)
        
        try:
            assert db is not None
            # 测试会话是否可以执行查询
            result = db.execute("SELECT 1").scalar()
            assert result == 1
        finally:
            try:
                next(db_gen)
            except StopIteration:
                pass
    
    def test_review_session_model(self, test_db_session, setup_test_database):
        """测试ReviewSession模型"""
        # 创建ReviewSession实例
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            pr_description="Test description",
            diff="test diff",
            status="pending",
            start_time=datetime.utcnow()
        )
        
        # 添加到数据库
        test_db_session.add(session)
        test_db_session.commit()
        
        # 验证数据
        assert session.id is not None
        assert session.repo_name == "test/repo"
        assert session.pr_number == 123
        assert session.pr_title == "Test PR"
        assert session.pr_description == "Test description"
        assert session.diff == "test diff"
        assert session.status == "pending"
        assert session.start_time is not None
        assert session.end_time is None
        assert session.duration is None
    
    def test_review_result_model(self, test_db_session, setup_test_database):
        """测试ReviewResult模型"""
        # 先创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="completed"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 创建ReviewResult
        result = ReviewResult(
            session_id=session.id,
            agent_name="static_analyst",
            result_data='{"analysis": "Test result", "issues": []}',
            score=0.85,
            execution_time=5.2
        )
        
        test_db_session.add(result)
        test_db_session.commit()
        
        # 验证数据
        assert result.id is not None
        assert result.session_id == session.id
        assert result.agent_name == "static_analyst"
        assert result.result_data == '{"analysis": "Test result", "issues": []}'
        assert result.score == 0.85
        assert result.execution_time == 5.2
        assert result.created_at is not None
    
    def test_review_session_relationship(self, test_db_session, setup_test_database):
        """测试ReviewSession与ReviewResult的关系"""
        # 创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="completed"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 创建多个ReviewResult
        results = [
            ReviewResult(
                session_id=session.id,
                agent_name="static_analyst",
                result_data='{"issues": []}',
                score=0.9
            ),
            ReviewResult(
                session_id=session.id,
                agent_name="security_expert",
                result_data='{"vulnerabilities": []}',
                score=0.95
            )
        ]
        
        for result in results:
            test_db_session.add(result)
        
        test_db_session.commit()
        
        # 验证关系
        assert len(session.results) == 2
        assert session.results[0].agent_name == "static_analyst"
        assert session.results[1].agent_name == "security_expert"
        
        # 验证反向关系
        for result in results:
            assert result.session == session
    
    def test_review_session_update_status(self, test_db_session, setup_test_database):
        """测试更新ReviewSession状态"""
        # 创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="pending"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 更新状态
        session.status = "running"
        session.start_time = datetime.utcnow()
        test_db_session.commit()
        
        # 验证更新
        updated_session = test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first()
        assert updated_session.status == "running"
        assert updated_session.start_time is not None
        
        # 完成状态
        updated_session.status = "completed"
        updated_session.end_time = datetime.utcnow()
        updated_session.duration = (updated_session.end_time - updated_session.start_time).total_seconds()
        test_db_session.commit()
        
        # 验证完成状态
        completed_session = test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first()
        assert completed_session.status == "completed"
        assert completed_session.end_time is not None
        assert completed_session.duration is not None
        assert completed_session.duration > 0
    
    def test_review_session_query(self, test_db_session, setup_test_database):
        """测试ReviewSession查询"""
        # 创建多个ReviewSession
        sessions = [
            ReviewSession(
                repo_name="test/repo1",
                pr_number=123,
                pr_title="Test PR 1",
                status="completed"
            ),
            ReviewSession(
                repo_name="test/repo2",
                pr_number=456,
                pr_title="Test PR 2",
                status="running"
            ),
            ReviewSession(
                repo_name="test/repo1",
                pr_number=789,
                pr_title="Test PR 3",
                status="pending"
            )
        ]
        
        for session in sessions:
            test_db_session.add(session)
        
        test_db_session.commit()
        
        # 测试查询
        # 按仓库名查询
        repo_sessions = test_db_session.query(ReviewSession).filter(ReviewSession.repo_name == "test/repo1").all()
        assert len(repo_sessions) == 2
        
        # 按状态查询
        completed_sessions = test_db_session.query(ReviewSession).filter(ReviewSession.status == "completed").all()
        assert len(completed_sessions) == 1
        assert completed_sessions[0].pr_title == "Test PR 1"
        
        # 按PR编号查询
        pr_session = test_db_session.query(ReviewSession).filter(ReviewSession.pr_number == 456).first()
        assert pr_session is not None
        assert pr_session.pr_title == "Test PR 2"
        
        # 查询所有
        all_sessions = test_db_session.query(ReviewSession).all()
        assert len(all_sessions) == 3
    
    def test_review_result_query(self, test_db_session, setup_test_database):
        """测试ReviewResult查询"""
        # 创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="completed"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 创建多个ReviewResult
        results = [
            ReviewResult(
                session_id=session.id,
                agent_name="static_analyst",
                result_data='{"issues": []}',
                score=0.9,
                execution_time=5.0
            ),
            ReviewResult(
                session_id=session.id,
                agent_name="logic_reviewer",
                result_data='{"analysis": "Good"}',
                score=0.85,
                execution_time=3.0
            ),
            ReviewResult(
                session_id=session.id,
                agent_name="security_expert",
                result_data='{"vulnerabilities": []}',
                score=1.0,
                execution_time=7.0
            )
        ]
        
        for result in results:
            test_db_session.add(result)
        
        test_db_session.commit()
        
        # 测试查询
        # 按会话ID查询
        session_results = test_db_session.query(ReviewResult).filter(ReviewResult.session_id == session.id).all()
        assert len(session_results) == 3
        
        # 按Agent名称查询
        static_results = test_db_session.query(ReviewResult).filter(ReviewResult.agent_name == "static_analyst").all()
        assert len(static_results) == 1
        assert static_results[0].score == 0.9
        
        # 查询高分结果
        high_score_results = test_db_session.query(ReviewResult).filter(ReviewResult.score >= 0.9).all()
        assert len(high_score_results) == 2  # static_analyst和security_expert
        
        # 按执行时间查询
        fast_results = test_db_session.query(ReviewResult).filter(ReviewResult.execution_time <= 5.0).all()
        assert len(fast_results) == 2  # static_analyst和logic_reviewer
    
    def test_review_result_json_data(self, test_db_session, setup_test_database):
        """测试ReviewResult JSON数据处理"""
        # 创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="completed"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 创建带JSON数据的ReviewResult
        complex_data = {
            "analysis": "Complex analysis",
            "issues": [
                {
                    "type": "syntax_error",
                    "line": 10,
                    "severity": "high"
                },
                {
                    "type": "performance_issue",
                    "line": 20,
                    "severity": "medium"
                }
            ],
            "suggestions": ["Fix syntax", "Optimize performance"],
            "score": 0.75
        }
        
        result = ReviewResult(
            session_id=session.id,
            agent_name="comprehensive_analyzer",
            result_data=json.dumps(complex_data),
            score=0.75
        )
        
        test_db_session.add(result)
        test_db_session.commit()
        
        # 验证JSON数据
        retrieved_result = test_db_session.query(ReviewResult).filter(ReviewResult.id == result.id).first()
        assert retrieved_result is not None
        
        # 解析JSON数据
        parsed_data = json.loads(retrieved_result.result_data)
        assert parsed_data["analysis"] == "Complex analysis"
        assert len(parsed_data["issues"]) == 2
        assert parsed_data["issues"][0]["type"] == "syntax_error"
        assert len(parsed_data["suggestions"]) == 2
    
    def test_database_session_cleanup(self, test_db_session, setup_test_database):
        """测试数据库会话清理"""
        # 创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="completed"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 创建ReviewResult
        result = ReviewResult(
            session_id=session.id,
            agent_name="test_agent",
            result_data='{"test": "data"}',
            score=0.8
        )
        test_db_session.add(result)
        test_db_session.commit()
        
        # 验证数据存在
        assert test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first() is not None
        assert test_db_session.query(ReviewResult).filter(ReviewResult.session_id == session.id).first() is not None
        
        # 删除数据
        test_db_session.delete(session)
        test_db_session.commit()
        
        # 验证级联删除
        assert test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first() is None
        assert test_db_session.query(ReviewResult).filter(ReviewResult.session_id == session.id).first() is None
    
    def test_database_constraints(self, test_db_session, setup_test_database):
        """测试数据库约束"""
        # 测试ReviewSession必填字段
        session = ReviewSession()  # 缺少必填字段
        with pytest.raises(Exception):  # 应该抛出数据库约束错误
            test_db_session.add(session)
            test_db_session.commit()
        
        test_db_session.rollback()
        
        # 测试ReviewResult必填字段
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="pending"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # ReviewResult缺少session_id
        result = ReviewResult()  # 缺少必填字段
        with pytest.raises(Exception):  # 应该抛出数据库约束错误
            test_db_session.add(result)
            test_db_session.commit()
        
        test_db_session.rollback()
    
    def test_database_transaction(self, test_db_session, setup_test_database):
        """测试数据库事务"""
        # 创建ReviewSession
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="pending"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 开始事务
        try:
            # 创建ReviewResult
            result = ReviewResult(
                session_id=session.id,
                agent_name="test_agent",
                result_data='{"test": "data"}',
                score=0.8
            )
            test_db_session.add(result)
            
            # 更新ReviewSession状态
            session.status = "running"
            
            # 模拟错误
            raise Exception("Simulated error")
            
        except Exception:
            # 回滚事务
            test_db_session.rollback()
        
        # 验证事务回滚
        updated_session = test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first()
        assert updated_session.status == "pending"  # 状态应该没有被更新
        
        result_count = test_db_session.query(ReviewResult).filter(ReviewResult.session_id == session.id).count()
        assert result_count == 0  # ReviewResult应该没有被创建


@pytest.mark.database
class TestDatabaseIntegration:
    """测试数据库集成"""
    
    def test_full_database_workflow(self, test_db_session, setup_test_database):
        """测试完整数据库工作流程"""
        # 1. 创建审查会话
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            pr_description="Test description",
            diff="test diff",
            status="pending"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 2. 更新状态为运行中
        session.status = "running"
        session.start_time = datetime.utcnow()
        test_db_session.commit()
        
        # 3. 模拟Agent执行并保存结果
        agent_results = [
            {
                "agent_name": "static_analyst",
                "result_data": json.dumps({"analysis": "Static analysis complete", "issues": []}),
                "score": 0.9,
                "execution_time": 5.0
            },
            {
                "agent_name": "logic_reviewer",
                "result_data": json.dumps({"analysis": "Logic analysis complete", "issues": []}),
                "score": 0.85,
                "execution_time": 3.0
            },
            {
                "agent_name": "security_expert",
                "result_data": json.dumps({"analysis": "Security analysis complete", "vulnerabilities": []}),
                "score": 1.0,
                "execution_time": 7.0
            }
        ]
        
        for agent_result in agent_results:
            result = ReviewResult(
                session_id=session.id,
                **agent_result
            )
            test_db_session.add(result)
        
        test_db_session.commit()
        
        # 4. 完成审查
        session.status = "completed"
        session.end_time = datetime.utcnow()
        session.duration = (session.end_time - session.start_time).total_seconds()
        test_db_session.commit()
        
        # 5. 验证完整数据
        # 验证会话数据
        completed_session = test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first()
        assert completed_session.status == "completed"
        assert completed_session.start_time is not None
        assert completed_session.end_time is not None
        assert completed_session.duration > 0
        
        # 验证结果数据
        results = test_db_session.query(ReviewResult).filter(ReviewResult.session_id == session.id).all()
        assert len(results) == 3
        
        # 验证每个Agent的结果
        agent_names = [result.agent_name for result in results]
        expected_agents = ["static_analyst", "logic_reviewer", "security_expert"]
        for agent in expected_agents:
            assert agent in agent_names
        
        # 验证结果数据完整性
        for result in results:
            assert result.result_data is not None
            assert result.score > 0
            assert result.execution_time > 0
            assert result.created_at is not None
            
            # 解析JSON数据
            parsed_data = json.loads(result.result_data)
            assert "analysis" in parsed_data
    
    def test_database_performance(self, test_db_session, setup_test_database):
        """测试数据库性能"""
        import time
        
        # 创建大量测试数据
        sessions = []
        results = []
        
        start_time = time.time()
        
        for i in range(100):
            # 创建ReviewSession
            session = ReviewSession(
                repo_name=f"test/repo{i%10}",  # 10个不同仓库
                pr_number=i+1,
                pr_title=f"Test PR {i+1}",
                pr_description=f"Description {i+1}",
                diff=f"diff {i}",
                status="completed"
            )
            test_db_session.add(session)
            sessions.append(session)
        
        test_db_session.commit()
        
        # 为每个会话创建结果
        for session in sessions:
            for agent_name in ["static_analyst", "logic_reviewer", "security_expert"]:
                result = ReviewResult(
                    session_id=session.id,
                    agent_name=agent_name,
                    result_data=json.dumps({"test": f"data_{agent_name}"}),
                    score=0.8 + (hash(agent_name) % 20) / 100,
                    execution_time=5.0
                )
                results.append(result)
                test_db_session.add(result)
        
        test_db_session.commit()
        
        insertion_time = time.time() - start_time
        
        # 验证插入性能
        assert insertion_time < 10.0  # 应该在10秒内完成
        
        # 测试查询性能
        query_start = time.time()
        
        # 查询特定仓库的所有会话
        repo_sessions = test_db_session.query(ReviewSession).filter(ReviewSession.repo_name == "test/repo1").all()
        assert len(repo_sessions) == 10
        
        # 查询所有结果
        all_results = test_db_session.query(ReviewResult).all()
        assert len(all_results) == 300  # 100 sessions * 3 agents
        
        # 查询高分结果
        high_score_results = test_db_session.query(ReviewResult).filter(ReviewResult.score >= 0.9).all()
        assert len(high_score_results) > 0
        
        query_time = time.time() - query_start
        assert query_time < 1.0  # 查询应该在1秒内完成
    
    def test_database_error_handling(self, test_db_session, setup_test_database):
        """测试数据库错误处理"""
        # 测试重复插入
        session = ReviewSession(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="pending"
        )
        test_db_session.add(session)
        test_db_session.commit()
        
        # 尝试插入相同ID的会话（应该失败）
        duplicate_session = ReviewSession(
            id=session.id,  # 使用相同ID
            repo_name="test/repo2",
            pr_number=456,
            pr_title="Test PR 2",
            status="pending"
        )
        
        with pytest.raises(Exception):  # 应该抛出数据库错误
            test_db_session.add(duplicate_session)
            test_db_session.commit()
        
        test_db_session.rollback()
        
        # 验证原始数据仍然存在
        original_session = test_db_session.query(ReviewSession).filter(ReviewSession.id == session.id).first()
        assert original_session is not None
        assert original_session.repo_name == "test/repo"
    
    def test_database_connection_handling(self, test_engine, setup_test_database):
        """测试数据库连接处理"""
        # 测试连接池
        connections = []
        
        for i in range(5):
            conn = test_engine.connect()
            result = conn.execute("SELECT 1").scalar()
            assert result == 1
            connections.append(conn)
        
        # 关闭所有连接
        for conn in connections:
            conn.close()
        
        # 测试重新连接
        new_conn = test_engine.connect()
        result = new_conn.execute("SELECT 1").scalar()
        assert result == 1
        new_conn.close()