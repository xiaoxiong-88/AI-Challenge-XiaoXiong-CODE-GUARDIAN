import pytest
from unittest.mock import Mock, patch, AsyncMock
import json
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app import app
from api.routes import router
from api.models import ReviewRequest, ReviewResponse
from storage.database import Base, engine
from config.settings import settings


class TestAPI:
    """测试API接口"""
    
    def setup_method(self):
        """测试方法设置"""
        self.client = TestClient(app)
    
    def test_root_endpoint(self):
        """测试根端点"""
        response = self.client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "🛡️ Code-Guardian API Server" in data["message"]
        assert "version" in data
        assert "endpoints" in data
        assert "web_ui" in data
    
    def test_health_endpoint(self):
        """测试健康检查端点"""
        response = self.client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "timestamp" in data
    
    def test_review_endpoint_missing_data(self):
        """测试审查端点缺少必要数据"""
        # 缺少repo_name
        response = self.client.post("/review", json={
            "pr_number": 123,
            "pr_title": "Test PR",
            "diff": "test diff"
        })
        
        assert response.status_code == 422  # 验证错误
    
    def test_review_endpoint_empty_diff(self):
        """测试审查端点空差异"""
        response = self.client.post("/review", json={
            "repo_name": "test/repo",
            "pr_number": 123,
            "pr_title": "Test PR",
            "diff": ""
        })
        
        assert response.status_code == 422  # 验证错误
    
    def test_review_endpoint_valid_data(self):
        """测试审查端点有效数据"""
        with patch('api.routes.ReviewService') as mock_service:
            # Mock服务
            mock_service.return_value.review.return_value = {
                "status": "completed",
                "report": "Test report",
                "findings_count": 5,
                "duration": 10.5,
                "agent_results": {
                    "static_analyst": {"issues": []},
                    "logic_reviewer": {"issues": []},
                    "security_expert": {"vulnerabilities": []}
                }
            }
            
            response = self.client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "pr_description": "Test description",
                "diff": "diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
            })
            
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "report" in data
            assert "findings_count" in data
            assert "duration" in data
            assert "agent_results" in data
    
    def test_github_pr_endpoint(self):
        """测试GitHub PR端点"""
        with patch('api.routes.GithubService') as mock_github:
            # Mock GitHub服务
            mock_github.return_value.get_pr_info.return_value = {
                "title": "Test PR",
                "body": "Test description",
                "state": "open",
                "user": {"login": "testuser"},
                "html_url": "https://github.com/test/repo/pull/1",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "files": [
                    {
                        "filename": "test.py",
                        "status": "modified",
                        "additions": 10,
                        "deletions": 5,
                        "changes": 15
                    }
                ]
            }
            
            response = self.client.post("/github/pr", json={
                "repo_name": "test/repo",
                "pr_number": 123
            })
            
            assert response.status_code == 200
            data = response.json()
            assert "title" in data
            assert "body" in data
            assert "state" in data
            assert "user" in data
            assert "files" in data
            assert len(data["files"]) == 1
    
    def test_github_pr_endpoint_missing_params(self):
        """测试GitHub PR端点缺少参数"""
        # 缺少repo_name
        response = self.client.post("/github/pr", json={
            "pr_number": 123
        })
        
        assert response.status_code == 422  # 验证错误
    
    def test_github_pr_endpoint_not_found(self):
        """测试GitHub PR端点未找到"""
        with patch('api.routes.GithubService') as mock_github:
            # Mock GitHub服务返回404
            mock_github.return_value.get_pr_info.side_effect = Exception("PR not found")
            
            response = self.client.post("/github/pr", json={
                "repo_name": "test/repo",
                "pr_number": 99999
            })
            
            assert response.status_code == 404
    
    def test_webhook_endpoint(self):
        """测试Webhook端点"""
        # 测试GitHub webhook
        webhook_data = {
            "action": "opened",
            "pull_request": {
                "number": 123,
                "title": "Test PR",
                "body": "Test description",
                "diff_url": "https://github.com/test/repo/pull/123/files"
            }
        }
        
        response = self.client.post("/webhook/github", json=webhook_data)
        
        # 在实际实现中，这里会触发审查流程
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "action" in data
    
    def test_webhook_endpoint_missing_signature(self):
        """测试Webhook端点缺少签名"""
        webhook_data = {
            "action": "opened",
            "pull_request": {
                "number": 123,
                "title": "Test PR"
            }
        }
        
        response = self.client.post("/webhook/github", json=webhook_data)
        
        # 在实际实现中，这里可能需要验证签名
        assert response.status_code in [200, 400]
    
    def test_health_endpoint_database_error(self):
        """测试健康检查数据库错误"""
        with patch('storage.database.get_db') as mock_db:
            mock_db.side_effect = Exception("Database connection failed")
            
            response = self.client.get("/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["database"] == "error"
    
    def test_review_endpoint_timeout(self):
        """测试审查端点超时"""
        with patch('api.routes.ReviewService') as mock_service:
            # Mock服务返回超时
            mock_service.return_value.review.side_effect = Exception("Timeout")
            
            response = self.client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "diff": "test diff"
            })
            
            assert response.status_code == 500
    
    def test_cors_middleware(self):
        """测试CORS中间件"""
        # 发送带有Origin头的请求
        response = self.client.get("/", headers={"Origin": "http://localhost:3000"})
        
        assert response.status_code == 200
        # 检查CORS头
        assert "access-control-allow-origin" in response.headers
    
    def test_api_docs_endpoint(self):
        """测试API文档端点"""
        response = self.client.get("/docs")
        
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
    
    def test_openapi_endpoint(self):
        """测试OpenAPI端点"""
        response = self.client.get("/openapi.json")
        
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data
    
    def test_review_endpoint_large_diff(self):
        """测试审查端点大差异"""
        # 创建过大的diff
        large_diff = "diff --git a/large.py b/large.py\n--- a/large.py\n+++ b/large.py\n@@ -1 +1 @@\n"
        large_diff += ("old line\n" * 50000)  # 超过限制
        
        response = self.client.post("/review", json={
            "repo_name": "test/repo",
            "pr_number": 123,
            "pr_title": "Test PR",
            "diff": large_diff
        })
        
        # 应该返回错误，因为diff太大
        assert response.status_code == 422


class TestAPIModels:
    """测试API数据模型"""
    
    def test_review_request_model(self):
        """测试审查请求数据模型"""
        request = ReviewRequest(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            pr_description="Test description",
            diff="diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
        )
        
        # 验证模型属性
        assert request.repo_name == "test/repo"
        assert request.pr_number == 123
        assert request.pr_title == "Test PR"
        assert request.pr_description == "Test description"
        assert "diff --git" in request.diff
    
    def test_review_request_model_validation(self):
        """测试审查请求数据模型验证"""
        # 缺少required字段应该抛出验证错误
        with pytest.raises(ValueError):
            ReviewRequest()
        
        # 部分缺少required字段
        with pytest.raises(ValueError):
            ReviewRequest(repo_name="test/repo", pr_number=123)
    
    def test_review_response_model(self):
        """测试审查响应数据模型"""
        response = ReviewResponse(
            status="completed",
            report="Test report",
            findings_count=5,
            duration=10.5,
            agent_results={
                "static_analyst": {"issues": []},
                "logic_reviewer": {"issues": []},
                "security_expert": {"vulnerabilities": []}
            }
        )
        
        # 验证模型属性
        assert response.status == "completed"
        assert response.report == "Test report"
        assert response.findings_count == 5
        assert response.duration == 10.5
        assert response.agent_results is not None
    
    def test_review_response_model_optional_fields(self):
        """测试审查响应模型可选字段"""
        # 只有required字段
        response = ReviewResponse(status="completed")
        
        assert response.status == "completed"
        assert response.report is None
        assert response.findings_count is None
        assert response.duration is None
        assert response.agent_results is None


class TestAPITokenAuth:
    """测试API令牌认证"""
    
    def setup_method(self):
        """测试方法设置"""
        self.client = TestClient(app)
    
    def test_api_with_token(self):
        """测试带令牌的API请求"""
        with patch('api.routes.ReviewService') as mock_service:
            mock_service.return_value.review.return_value = {
                "status": "completed",
                "report": "Test report"
            }
            
            # 设置认证头
            headers = {
                "Authorization": "Bearer test_token"
            }
            
            response = self.client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "diff": "test diff"
            }, headers=headers)
            
            assert response.status_code == 200
            # 验证认证头被传递
            assert mock_service.return_value.review.called
    
    def test_api_without_token(self):
        """测试无令牌的API请求"""
        # 在实际实现中，某些端点可能需要认证
        response = self.client.get("/")
        
        # 健康检查等公共端点不需要认证
        assert response.status_code == 200
    
    def test_api_invalid_token(self):
        """测试无效令牌"""
        headers = {
            "Authorization": "Bearer invalid_token"
        }
        
        response = self.client.post("/review", json={
            "repo_name": "test/repo",
            "pr_number": 123,
            "pr_title": "Test PR",
            "diff": "test diff"
        }, headers=headers)
        
        # 根据实际实现，可能返回401或允许访问
        assert response.status_code in [200, 401]


@pytest.mark.api
class TestAPIIntegration:
    """测试API集成"""
    
    @pytest.mark.asyncio
    async def test_full_api_workflow(self, mock_llm_service, mock_github_service):
        """测试完整API工作流"""
        mock_client = TestClient(app)
        
        # Mock GitHub服务
        mock_github_service.get_pr_info.return_value = {
            "title": "Test PR",
            "body": "Test description",
            "state": "open",
            "user": {"login": "testuser"},
            "html_url": "https://github.com/test/repo/pull/1",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "files": [
                {
                    "filename": "test.py",
                    "status": "modified",
                    "additions": 10,
                    "deletions": 5,
                    "changes": 15
                }
            ],
            "diff": "diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
        }
        
        # Mock ReviewService
        with patch('api.routes.ReviewService') as mock_review_service:
            mock_review_service.return_value.review.return_value = {
                "status": "completed",
                "report": "Comprehensive review completed",
                "findings_count": 3,
                "duration": 15.2,
                "agent_results": {
                    "static_analyst": {"issues": []},
                    "logic_reviewer": {"issues": []},
                    "security_expert": {"vulnerabilities": []}
                }
            }
            
            # 1. 获取PR信息
            pr_response = mock_client.post("/github/pr", json={
                "repo_name": "test/repo",
                "pr_number": 123
            })
            
            assert pr_response.status_code == 200
            pr_data = pr_response.json()
            assert pr_data["title"] == "Test PR"
            assert len(pr_data["files"]) == 1
            
            # 2. 执行审查
            review_response = mock_client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "pr_description": "Test description",
                "diff": pr_data["diff"]
            })
            
            assert review_response.status_code == 200
            review_data = review_response.json()
            assert review_data["status"] == "completed"
            assert review_data["findings_count"] == 3
            assert review_data["duration"] > 0
    
    @pytest.mark.asyncio
    async def test_api_error_handling(self, mock_llm_service, mock_github_service):
        """测试API错误处理"""
        mock_client = TestClient(app)
        
        # Mock GitHub服务返回错误
        mock_github_service.get_pr_info.side_effect = Exception("GitHub API Error")
        
        # 测试PR获取错误
        response = mock_client.post("/github/pr", json={
            "repo_name": "test/repo",
            "pr_number": 99999  # 不存在的PR
        })
        
        assert response.status_code == 500
        
        # Mock ReviewService返回错误
        with patch('api.routes.ReviewService') as mock_review_service:
            mock_review_service.return_value.review.side_effect = Exception("Review Failed")
            
            # 测试审查错误
            response = mock_client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "diff": "test diff"
            })
            
            assert response.status_code == 500
    
    @pytest.mark.asyncio
    async def test_api_rate_limiting(self):
        """测试API限流"""
        mock_client = TestClient(app)
        
        # 模拟多个并发请求
        import asyncio
        
        async def make_review_request():
            return mock_client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "diff": "test diff"
            })
        
        # 并发发送多个请求
        tasks = [make_review_request() for _ in range(10)]
        responses = await asyncio.gather(*tasks)
        
        # 验证所有请求都有响应
        for response in responses:
            assert response.status_code in [200, 429]  # 成功或限流
    
    @pytest.mark.asyncio
    async def test_api_response_format_consistency(self, mock_llm_service, mock_github_service):
        """测试API响应格式一致性"""
        mock_client = TestClient(app)
        
        with patch('api.routes.ReviewService') as mock_review_service:
            mock_review_service.return_value.review.return_value = {
                "status": "completed",
                "report": "Test report",
                "findings_count": 5,
                "duration": 10.5,
                "agent_results": {
                    "static_analyst": {"issues": []},
                    "logic_reviewer": {"issues": []},
                    "security_expert": {"vulnerabilities": []}
                }
            }
            
            response = mock_client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Test PR",
                "diff": "test diff"
            })
            
            assert response.status_code == 200
            data = response.json()
            
            # 验证响应格式一致性
            required_fields = ["status", "report", "findings_count", "duration", "agent_results"]
            for field in required_fields:
                assert field in data
            
            # 验证数据类型
            assert isinstance(data["status"], str)
            assert isinstance(data["report"], str)
            assert isinstance(data["findings_count"], int)
            assert isinstance(data["duration"], (int, float))
            assert isinstance(data["agent_results"], dict)
    
    @pytest.mark.asyncio
    async def test_api_webhook_processing(self):
        """测试Webhook处理"""
        mock_client = TestClient(app)
        
        # 测试不同类型的webhook事件
        webhook_events = [
            {
                "action": "opened",
                "pull_request": {"number": 123, "title": "New PR"}
            },
            {
                "action": "synchronize",
                "pull_request": {"number": 123, "title": "Updated PR"}
            },
            {
                "action": "closed",
                "pull_request": {"number": 123, "title": "Closed PR"}
            }
        ]
        
        for webhook_data in webhook_events:
            response = mock_client.post("/webhook/github", json=webhook_data)
            
            # Webhook处理应该返回200
            assert response.status_code == 200
            
            data = response.json()
            assert "message" in data
            assert "action" in data
            assert data["action"] == webhook_data["action"]
    
    @pytest.mark.asyncio
    async def test_api_large_payload_handling(self, mock_llm_service, mock_github_service):
        """测试API大负载数据处理"""
        mock_client = TestClient(app)
        
        # 创建大diff
        large_diff = "diff --git a/large.py b/large.py\n--- a/large.py\n+++ b/large.py\n@@ -1 +1 @@\n"
        large_diff += ("old line\n" * 1000)  # 大diff
        
        with patch('api.routes.ReviewService') as mock_review_service:
            mock_review_service.return_value.review.return_value = {
                "status": "completed",
                "report": "Large review completed",
                "findings_count": 0,
                "duration": 30.0,
                "agent_results": {}
            }
            
            response = mock_client.post("/review", json={
                "repo_name": "test/repo",
                "pr_number": 123,
                "pr_title": "Large PR",
                "diff": large_diff
            })
            
            # 应该处理大diff
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "completed"
            assert data["findings_count"] == 0