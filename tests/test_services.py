import pytest
from unittest.mock import Mock, patch, AsyncMock
import json
import tempfile
import os
from pathlib import Path

from services.llm_service import LLMService
from services.github_service import GitHubService
from services.git_service import GitService
from services.vectordb_service import VectorDBService


class TestLLMService:
    """测试LLM服务"""
    
    def test_llm_service_initialization(self, test_env_vars):
        """测试LLM服务初始化"""
        service = LLMService()
        assert service.api_key == "test_zhipu_key"
        assert service.model == "glm-4"
        assert service.temperature == 0.7
        assert service.max_tokens == 4000
    
    @pytest.mark.asyncio
    async def test_generate_response(self, test_env_vars):
        """测试生成响应"""
        with patch('zhipuai.ZhipuAI') as mock_zhipuai:
            mock_client = Mock()
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content="Mock AI response"))]
            mock_client.chat.completions.create.return_value = mock_response
            mock_zhipuai.return_value = mock_client
            
            service = LLMService()
            result = await service.generate_response("Test prompt")
            
            assert result == "Mock AI response"
            mock_client.chat.completions.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_analyze_code(self, test_env_vars):
        """测试代码分析"""
        with patch('zhipuai.ZhipuAI') as mock_zhipuai:
            mock_client = Mock()
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content=json.dumps({
                "analysis": "Code analysis result",
                "suggestions": ["Suggestion 1", "Suggestion 2"],
                "score": 0.85
            })))]
            mock_client.chat.completions.create.return_value = mock_response
            mock_zhipuai.return_value = mock_client
            
            service = LLMService()
            result = await service.analyze_code("def test(): pass", "static_analysis")
            
            assert "analysis" in result
            assert "suggestions" in result
            assert "score" in result
            assert result["score"] == 0.85
    
    @pytest.mark.asyncio
    async def test_generate_response_error(self, test_env_vars):
        """测试生成响应错误处理"""
        with patch('zhipuai.ZhipuAI') as mock_zhipuai:
            mock_client = Mock()
            mock_client.chat.completions.create.side_effect = Exception("API Error")
            mock_zhipuai.return_value = mock_client
            
            service = LLMService()
            with pytest.raises(Exception, match="API Error"):
                await service.generate_response("Test prompt")
    
    @pytest.mark.asyncio
    async def test_analyze_code_invalid_json(self, test_env_vars):
        """测试无效JSON处理"""
        with patch('zhipuai.ZhipuAI') as mock_zhipuai:
            mock_client = Mock()
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content="Invalid JSON response"))]
            mock_client.chat.completions.create.return_value = mock_response
            mock_zhipuai.return_value = mock_client
            
            service = LLMService()
            result = await service.analyze_code("def test(): pass", "static_analysis")
            
            # 应该返回原始响应而不是解析后的JSON
            assert result == {"error": "Invalid JSON response"}


class TestGithubService:
    """测试GitHub服务"""
    
    def test_github_service_initialization(self, test_env_vars):
        """测试GitHub服务初始化"""
        service = GithubService()
        assert service.token == "test_github_token"
        assert service.api_base == "https://api.github.com"
    
    @pytest.mark.asyncio
    async def test_get_pr_info(self, test_env_vars):
        """测试获取PR信息"""
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "title": "Test PR",
                "body": "Test PR description",
                "state": "open",
                "user": {"login": "testuser"},
                "html_url": "https://github.com/test/repo/pull/1",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            service = GithubService()
            result = await service.get_pr_info("test/repo", 123)
            
            assert result["title"] == "Test PR"
            assert result["state"] == "open"
            assert result["user"] == "testuser"
    
    @pytest.mark.asyncio
    async def test_get_pr_diff(self, test_env_vars):
        """测试获取PR差异"""
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.text = "diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1,3 +1,3 @@\n-def old():\n+def new():\n     pass"
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            service = GithubService()
            result = await service.get_pr_diff("test/repo", 123)
            
            assert "diff --git" in result
            assert "def new():" in result
    
    @pytest.mark.asyncio
    async def test_get_pr_files(self, test_env_vars):
        """测试获取PR文件列表"""
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {
                    "filename": "test.py",
                    "status": "modified",
                    "additions": 10,
                    "deletions": 5,
                    "changes": 15
                }
            ]
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            service = GithubService()
            result = await service.get_pr_files("test/repo", 123)
            
            assert len(result) == 1
            assert result[0]["filename"] == "test.py"
            assert result[0]["status"] == "modified"
    
    @pytest.mark.asyncio
    async def test_get_pr_info_with_auth(self, test_env_vars):
        """测试带认证的PR信息获取"""
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"title": "Test PR"}
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            service = GithubService()
            await service.get_pr_info("test/repo", 123)
            
            # 验证请求头中包含认证信息
            call_args = mock_client.get.call_args
            headers = call_args[1]['headers']
            assert 'Authorization' in headers
            assert headers['Authorization'] == 'token test_github_token'
    
    @pytest.mark.asyncio
    async def test_get_pr_info_error(self, test_env_vars):
        """测试PR信息获取错误处理"""
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 404
            mock_response.json.return_value = {"message": "Not Found"}
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            service = GithubService()
            with pytest.raises(Exception, match="GitHub API Error: 404"):
                await service.get_pr_info("test/repo", 99999)


class TestGitService:
    """测试Git服务"""
    
    def test_git_service_initialization(self):
        """测试Git服务初始化"""
        service = GitService()
        assert service.repo_path is None
    
    def test_parse_diff(self):
        """测试解析差异"""
        service = GitService()
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,3 +1,3 @@
-def old_function():
+def new_function():
     pass
'''
        result = service.parse_diff(diff_content)
        
        assert len(result) == 1
        assert result[0]['file'] == 'test.py'
        assert 'def old_function():' in result[0]['removed']
        assert 'def new_function():' in result[0]['added']
    
    def test_parse_diff_empty(self):
        """测试解析空差异"""
        service = GitService()
        result = service.parse_diff("")
        assert result == []
    
    def test_parse_diff_multiple_files(self):
        """测试解析多文件差异"""
        service = GitService()
        diff_content = '''diff --git a/file1.py b/file1.py
--- a/file1.py
+++ b/file1.py
@@ -1 +1 @@
-old1
+new1
diff --git a/file2.py b/file2.py
--- a/file2.py
+++ b/file2.py
@@ -1 +1 @@
-old2
+new2
'''
        result = service.parse_diff(diff_content)
        
        assert len(result) == 2
        assert result[0]['file'] == 'file1.py'
        assert result[1]['file'] == 'file2.py'
    
    def test_get_file_diff(self):
        """测试获取文件差异"""
        service = GitService()
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,3 +1,3 @@
-def old_function():
+def new_function():
     pass
'''
        result = service.get_file_diff(diff_content, 'test.py')
        
        assert 'def old_function():' in result['removed']
        assert 'def new_function():' in result['added']
    
    def test_get_file_diff_not_found(self):
        """测试获取不存在的文件差异"""
        service = GitService()
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1 +1 @@
-old
+new
'''
        result = service.get_file_diff(diff_content, 'nonexistent.py')
        
        assert result == {'removed': '', 'added': ''}
    
    def test_get_diff_stats(self):
        """测试获取差异统计"""
        service = GitService()
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,3 +1,3 @@
-def old_function():
-    return "old"
+def new_function():
+    return "new"
'''
        result = service.get_diff_stats(diff_content)
        
        assert result['additions'] == 2
        assert result['deletions'] == 2
        assert result['changes'] == 4
    
    def test_get_diff_stats_empty(self):
        """测试获取空差异统计"""
        service = GitService()
        result = service.get_diff_stats("")
        
        assert result['additions'] == 0
        assert result['deletions'] == 0
        assert result['changes'] == 0


class TestVectorDBService:
    """测试向量数据库服务"""
    
    def test_vectordb_service_initialization(self, test_env_vars, temp_directory):
        """测试向量数据库服务初始化"""
        service = VectorDBService(db_path=temp_directory)
        assert service.db_path == temp_directory
        assert service.db_type == "chroma"
    
    def test_vectordb_service_initialization_with_type(self, test_env_vars, temp_directory):
        """测试指定数据库类型的初始化"""
        service = VectorDBService(db_path=temp_directory, db_type="pinecone")
        assert service.db_type == "pinecone"
    
    @pytest.mark.asyncio
    async def test_add_document(self, test_env_vars, temp_directory):
        """测试添加文档"""
        with patch('chromadb.Client') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_client_class.return_value = mock_client
            
            service = VectorDBService(db_path=temp_directory)
            result = await service.add_document("test_id", "test_content", {"key": "value"})
            
            assert result is True
            mock_collection.add.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_similar(self, test_env_vars, temp_directory):
        """测试搜索相似文档"""
        with patch('chromadb.Client') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_collection.query.return_value = {
                'documents': ['Similar content 1', 'Similar content 2'],
                'metadatas': [{'key': 'value1'}, {'key': 'value2'}],
                'distances': [0.1, 0.2]
            }
            mock_client_class.return_value = mock_client
            
            service = VectorDBService(db_path=temp_directory)
            result = await service.search_similar("test_query", n_results=2)
            
            assert len(result) == 2
            assert result[0]['content'] == 'Similar content 1'
            assert result[0]['score'] == 0.9  # 1 - distance
            assert result[1]['content'] == 'Similar content 2'
            assert result[1]['score'] == 0.8
    
    @pytest.mark.asyncio
    async def test_delete_document(self, test_env_vars, temp_directory):
        """测试删除文档"""
        with patch('chromadb.Client') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_client_class.return_value = mock_client
            
            service = VectorDBService(db_path=temp_directory)
            result = await service.delete_document("test_id")
            
            assert result is True
            mock_collection.delete.assert_called_once_with(ids=["test_id"])
    
    @pytest.mark.asyncio
    async def test_add_document_error(self, test_env_vars, temp_directory):
        """测试添加文档错误处理"""
        with patch('chromadb.Client') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            mock_collection.add.side_effect = Exception("Database Error")
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_client_class.return_value = mock_client
            
            service = VectorDBService(db_path=temp_directory)
            result = await service.add_document("test_id", "test_content")
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_search_similar_empty_result(self, test_env_vars, temp_directory):
        """测试空搜索结果"""
        with patch('chromadb.Client') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_collection.query.return_value = {
                'documents': [],
                'metadatas': [],
                'distances': []
            }
            mock_client_class.return_value = mock_client
            
            service = VectorDBService(db_path=temp_directory)
            result = await service.search_similar("test_query")
            
            assert result == []


@pytest.mark.service
class TestServiceIntegration:
    """测试服务层集成"""
    
    @pytest.mark.asyncio
    async def test_github_and_llm_integration(self, test_env_vars):
        """测试GitHub和LLM服务集成"""
        with patch('httpx.AsyncClient') as mock_client_class, \
             patch('zhipuai.ZhipuAI') as mock_zhipuai:
            
            # Mock GitHub response
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.text = "diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            # Mock LLM response
            mock_zhipuai_client = Mock()
            mock_zhipuai_response = Mock()
            mock_zhipuai_response.choices = [Mock(message=Mock(content(json.dumps({
                "analysis": "Code looks good",
                "suggestions": [],
                "score": 0.9
            }))))]
            mock_zhipuai_client.chat.completions.create.return_value = mock_zhipuai_response
            mock_zhipuai.return_value = mock_zhipuai_client
            
            # Test integration
            github_service = GithubService()
            llm_service = LLMService()
            
            # Get PR diff
            diff = await github_service.get_pr_diff("test/repo", 123)
            
            # Analyze diff with LLM
            analysis = await llm_service.analyze_code(diff, "static_analysis")
            
            assert "diff --git" in diff
            assert "analysis" in analysis
            assert analysis["score"] == 0.9
    
    @pytest.mark.asyncio
    async def test_git_and_vectordb_integration(self, temp_directory):
        """测试Git和向量数据库服务集成"""
        with patch('chromadb.Client') as mock_client_class:
            # Mock vector database
            mock_client = Mock()
            mock_collection = Mock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_collection.query.return_value = {
                'documents': ['Similar code pattern'],
                'metadatas': [{'type': 'function'}],
                'distances': [0.1]
            }
            mock_client_class.return_value = mock_client
            
            # Test integration
            git_service = GitService()
            vectordb_service = VectorDBService(db_path=temp_directory)
            
            # Parse diff
            diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1 +1 @@
-def old_func(): pass
+def new_func(): pass
'''
            parsed_diff = git_service.parse_diff(diff_content)
            
            # Add to vector database
            for diff in parsed_diff:
                await vectordb_service.add_document(
                    f"{diff['file']}_added",
                    diff['added'],
                    {"file": diff['file'], "type": "added"}
                )
            
            # Search for similar code
            similar_results = await vectordb_service.search_similar("def func(): pass")
            
            assert len(parsed_diff) == 1
            assert len(similar_results) >= 0
    
    @pytest.mark.asyncio
    async def test_full_service_workflow(self, test_env_vars, temp_directory):
        """测试完整服务工作流程"""
        with patch('httpx.AsyncClient') as mock_client_class, \
             patch('zhipuai.ZhipuAI') as mock_zhipuai, \
             patch('chromadb.Client') as mock_chroma:
            
            # Mock GitHub
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.text = "diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            # Mock LLM
            mock_zhipuai_client = Mock()
            mock_zhipuai_response = Mock()
            mock_zhipuai_response.choices = [Mock(message=Mock(content(json.dumps({
                "analysis": "Good code",
                "suggestions": ["Minor improvement"],
                "score": 0.85
            }))))]
            mock_zhipuai_client.chat.completions.create.return_value = mock_zhipuai_response
            mock_zhipuai.return_value = mock_zhipuai_client
            
            # Mock Vector DB
            mock_chroma_client = Mock()
            mock_collection = Mock()
            mock_chroma_client.get_or_create_collection.return_value = mock_collection
            mock_collection.query.return_value = {
                'documents': ['Similar code'],
                'metadatas': [{'type': 'similar'}],
                'distances': [0.2]
            }
            mock_collection.add.return_value = None
            mock_chroma.return_value = mock_chroma_client
            
            # Initialize services
            github_service = GithubService()
            git_service = GitService()
            llm_service = LLMService()
            vectordb_service = VectorDBService(db_path=temp_directory)
            
            # Full workflow
            # 1. Get PR diff from GitHub
            diff = await github_service.get_pr_diff("test/repo", 123)
            
            # 2. Parse diff with Git service
            parsed_diff = git_service.parse_diff(diff)
            
            # 3. Store in vector database
            for diff_item in parsed_diff:
                await vectordb_service.add_document(
                    f"{diff_item['file']}_diff",
                    diff_item['added'],
                    {"file": diff_item['file']}
                )
            
            # 4. Search for similar code patterns
            similar_code = await vectordb_service.search_similar("def function(): pass")
            
            # 5. Analyze code with LLM
            analysis = await llm_service.analyze_code(diff, "comprehensive_analysis")
            
            # Verify workflow results
            assert "diff --git" in diff
            assert len(parsed_diff) > 0
            assert isinstance(similar_code, list)
            assert "analysis" in analysis
            assert analysis["score"] > 0.8