import pytest
from unittest.mock import Mock, patch, AsyncMock
import json
import asyncio
from datetime import datetime

from workflow.state import ReviewState
from workflow.graph_builder import ReviewGraphBuilder


class TestReviewState:
    """测试审查状态"""
    
    def test_state_initialization(self):
        """测试状态初始化"""
        state = ReviewState()
        
        assert state.repo_name == ""
        assert state.pr_number == 0
        assert state.pr_title == ""
        assert state.pr_description == ""
        assert state.diff == ""
        assert state.status == "pending"
        assert state.agent_results == {}
        assert state.start_time is None
        assert state.end_time is None
    
    def test_state_with_data(self):
        """测试带数据的状态初始化"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            pr_description="Test description",
            diff="diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
        )
        
        assert state.repo_name == "test/repo"
        assert state.pr_number == 123
        assert state.pr_title == "Test PR"
        assert state.pr_description == "Test description"
        assert "diff --git" in state.diff
        assert state.status == "pending"
    
    def test_state_update_status(self):
        """测试状态更新"""
        state = ReviewState()
        
        # 测试状态更新
        state.update_status("running")
        assert state.status == "running"
        
        state.update_status("completed")
        assert state.status == "completed"
        
        state.update_status("failed")
        assert state.status == "failed"
    
    def test_state_set_agent_result(self):
        """测试设置Agent结果"""
        state = ReviewState()
        
        # 设置Agent结果
        agent_result = {"analysis": "Test result", "score": 0.85}
        state.set_agent_result("static_analyst", agent_result)
        
        assert "static_analyst" in state.agent_results
        assert state.agent_results["static_analyst"] == agent_result
    
    def test_state_get_agent_result(self):
        """测试获取Agent结果"""
        state = ReviewState()
        
        # 设置Agent结果
        agent_result = {"analysis": "Test result", "score": 0.85}
        state.set_agent_result("static_analyst", agent_result)
        
        # 获取Agent结果
        result = state.get_agent_result("static_analyst")
        assert result == agent_result
        
        # 获取不存在的Agent结果
        result = state.get_agent_result("nonexistent")
        assert result is None
    
    def test_state_get_all_results(self):
        """测试获取所有结果"""
        state = ReviewState()
        
        # 设置多个Agent结果
        static_result = {"analysis": "Static analysis result", "issues": []}
        security_result = {"vulnerabilities": [], "score": 0.9}
        
        state.set_agent_result("static_analyst", static_result)
        state.set_agent_result("security_expert", security_result)
        
        # 获取所有结果
        all_results = state.get_all_agent_results()
        assert all_results == {
            "static_analyst": static_result,
            "security_expert": security_result
        }
    
    def test_state_mark_start_end(self):
        """测试标记开始和结束时间"""
        state = ReviewState()
        
        # 标记开始时间
        state.mark_start()
        assert state.start_time is not None
        assert isinstance(state.start_time, datetime)
        
        # 标记结束时间
        state.mark_end()
        assert state.end_time is not None
        assert isinstance(state.end_time, datetime)
        assert state.end_time > state.start_time
    
    def test_state_get_duration(self):
        """测试获取持续时间"""
        state = ReviewState()
        
        # 未设置时间时
        assert state.get_duration() == 0
        
        # 设置开始时间
        state.mark_start()
        import time
        time.sleep(0.01)
        
        # 设置结束时间
        state.mark_end()
        
        # 验证持续时间
        duration = state.get_duration()
        assert duration > 0
    
    def test_state_to_dict(self):
        """测试状态转字典"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            status="completed"
        )
        
        # 设置Agent结果
        agent_result = {"analysis": "Test result"}
        state.set_agent_result("static_analyst", agent_result)
        
        # 标记时间
        state.mark_start()
        state.mark_end()
        
        # 转换为字典
        state_dict = state.to_dict()
        
        assert state_dict["repo_name"] == "test/repo"
        assert state_dict["pr_number"] == 123
        assert state_dict["pr_title"] == "Test PR"
        assert state_dict["status"] == "completed"
        assert "static_analyst" in state_dict["agent_results"]
        assert state_dict["start_time"] is not None
        assert state_dict["end_time"] is not None
    
    def test_state_from_dict(self):
        """测试从字典创建状态"""
        state_data = {
            "repo_name": "test/repo",
            "pr_number": 123,
            "pr_title": "Test PR",
            "pr_description": "Test description",
            "diff": "test diff",
            "status": "running",
            "agent_results": {
                "static_analyst": {"analysis": "Test result"}
            },
            "start_time": None,
            "end_time": None
        }
        
        # 从字典创建状态
        state = ReviewState.from_dict(state_data)
        
        assert state.repo_name == "test/repo"
        assert state.pr_number == 123
        assert state.pr_title == "Test PR"
        assert state.pr_description == "Test description"
        assert state.diff == "test diff"
        assert state.status == "running"
        assert state.get_agent_result("static_analyst") == {"analysis": "Test result"}
    
    def test_state_validate(self):
        """测试状态验证"""
        # 空状态
        state = ReviewState()
        assert not state.validate()
        
        # 基本信息不完整
        state.repo_name = "test/repo"
        assert not state.validate()
        
        state.pr_number = 123
        assert not state.validate()
        
        state.pr_title = "Test PR"
        assert not state.validate()
        
        state.diff = "test diff"
        assert state.validate()
    
    def test_state_is_completed(self):
        """测试状态是否完成"""
        state = ReviewState()
        
        # 初始状态
        assert not state.is_completed()
        
        # 运行中状态
        state.update_status("running")
        assert not state.is_completed()
        
        # 完成状态
        state.update_status("completed")
        assert state.is_completed()
        
        # 失败状态
        state.update_status("failed")
        assert not state.is_completed()
    
    def test_state_get_completion_percentage(self):
        """测试获取完成百分比"""
        state = ReviewState()
        
        # 初始状态
        assert state.get_completion_percentage() == 0
        
        # 设置部分结果
        agent_result = {"analysis": "Test result"}
        state.set_agent_result("static_analyst", agent_result)
        assert state.get_completion_percentage() == 20  # 1/5 = 20%
        
        # 设置更多结果
        state.set_agent_result("logic_reviewer", agent_result)
        state.set_agent_result("security_expert", agent_result)
        state.set_agent_result("synthesizer", agent_result)
        assert state.get_completion_percentage() == 100


class TestReviewGraphBuilder:
    """测试审查图构建器"""
    
    def test_graph_builder_initialization(self):
        """测试图构建器初始化"""
        builder = ReviewGraphBuilder()
        assert builder.nodes == {}
        assert builder.edges == []
        assert builder.state is None
    
    def test_build_graph_with_basic_state(self):
        """测试构建基本状态图"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        assert graph is not None
        assert "static_analyst" in graph.nodes
        assert "logic_reviewer" in graph.nodes
        assert "security_expert" in graph.nodes
        assert "synthesizer" in graph.nodes
    
    def test_build_graph_with_full_state(self):
        """测试构建完整状态图"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            pr_description="Test description",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 验证节点数量
        assert len(graph.nodes) == 4
        
        # 验证边数量
        assert len(graph.edges) == 3  # synthesizer -> other three nodes
    
    def test_graph_with_custom_settings(self):
        """测试自定义配置的图"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 自定义配置
        builder = ReviewGraphBuilder(state)
        builder.settings = {
            "parallel_agents": False,
            "agent_timeout": 300
        }
        
        graph = builder.build()
        
        assert graph is not None
        assert len(graph.nodes) == 4
    
    def test_graph_validation(self):
        """测试图验证"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 验证图结构
        assert graph.validate()
        
        # 验证节点连接
        assert graph.has_path("synthesizer", "static_analyst")
        assert graph.has_path("synthesizer", "logic_reviewer")
        assert graph.has_path("synthesizer", "security_expert")
    
    def test_graph_node_creation(self):
        """测试节点创建"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        
        # 检查节点创建
        nodes = builder._create_nodes()
        
        assert "static_analyst" in nodes
        assert "logic_reviewer" in nodes
        assert "security_expert" in nodes
        assert "synthesizer" in nodes
        
        # 验证节点属性
        static_node = nodes["static_analyst"]
        assert static_node.name == "static_analyst"
        assert static_node.agent_type == "static_analyst"
        assert static_node.timeout == 60
    
    def test_graph_edge_creation(self):
        """测试边创建"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        
        # 创建边
        edges = builder._create_edges()
        
        assert len(edges) == 3
        
        # 验证边的内容
        for edge in edges:
            assert edge.source == "synthesizer"
            assert edge.target in ["static_analyst", "logic_reviewer", "security_expert"]
            assert edge.condition is None
    
    def test_graph_with_missing_pr_data(self):
        """测试缺少PR数据时的图构建"""
        state = ReviewState()
        
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 即使缺少必要数据，也应该构建出图
        assert graph is not None
    
    def test_graph_node_dependencies(self):
        """测试节点依赖关系"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 验证合成器依赖于所有其他节点
        dependencies = graph.get_dependencies("synthesizer")
        expected_deps = ["static_analyst", "logic_reviewer", "security_expert"]
        
        for dep in expected_deps:
            assert dep in dependencies
        
        # 验证其他节点没有依赖关系（除了合成器）
        for node_name in ["static_analyst", "logic_reviewer", "security_expert"]:
            dependencies = graph.get_dependencies(node_name)
            assert len(dependencies) == 0
    
    def test_graph_execution_order(self):
        """测试图执行顺序"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 获取执行顺序
        execution_order = graph.get_execution_order()
        
        # 验证顺序：其他节点先执行，合成器最后
        assert execution_order[-1] == "synthesizer"
        assert "static_analyst" in execution_order[:3]
        assert "logic_reviewer" in execution_order[:3]
        assert "security_expert" in execution_order[:3]
    
    def test_graph_with_parallel_execution(self):
        """测试并行执行配置"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 设置并行执行
        builder = ReviewGraphBuilder(state)
        builder.settings = {
            "parallel_agents": True,
            "max_workers": 4
        }
        
        graph = builder.build()
        
        # 验证图的并行配置
        assert graph.parallel_execution == True
        assert graph.max_workers == 4
    
    def test_graph_serial_execution(self):
        """测试串行执行配置"""
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 设置串行执行
        builder = ReviewGraphBuilder(state)
        builder.settings = {
            "parallel_agents": False,
            "max_workers": 1
        }
        
        graph = builder.build()
        
        # 验证图的串行配置
        assert graph.parallel_execution == False
        assert graph.max_workers == 1


@pytest.mark.workflow
class TestWorkflowIntegration:
    """测试工作流集成"""
    
    @pytest.mark.asyncio
    async def test_full_workflow_execution(self, mock_llm_service, mock_vectordb_service):
        """测试完整工作流执行"""
        from workflow.graph_builder import ReviewGraph
        
        # 创建状态
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            pr_description="Test description",
            diff="diff --git a/test.py b/test.py\n--- a/test.py\n+++ b/test.py\n@@ -1 +1 @@\n-old\n+new"
        )
        
        # 创建图
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 模拟Agent执行
        async def mock_static_analysis():
            await asyncio.sleep(0.1)
            return {"analysis": "Static analysis complete", "issues": []}
        
        async def mock_logic_analysis():
            await asyncio.sleep(0.1)
            return {"analysis": "Logic analysis complete", "issues": []}
        
        async def mock_security_analysis():
            await asyncio.sleep(0.1)
            return {"analysis": "Security analysis complete", "vulnerabilities": []}
        
        async def mock_synthesis():
            await asyncio.sleep(0.1)
            return {
                "summary": "All analyses complete",
                "total_issues": 0,
                "recommendations": ["Code looks good"]
            }
        
        # 替换节点执行函数
        graph.nodes["static_analyst"].execute = mock_static_analysis
        graph.nodes["logic_reviewer"].execute = mock_logic_analysis
        graph.nodes["security_expert"].execute = mock_security_analysis
        graph.nodes["synthesizer"].execute = mock_synthesis
        
        # 执行工作流
        result = await graph.execute()
        
        # 验证结果
        assert result is not None
        assert result["status"] == "completed"
        assert "summary" in result
        assert "total_issues" in result
        assert result["total_issues"] == 0
    
    @pytest.mark.asyncio
    async def test_workflow_with_error_handling(self, mock_llm_service, mock_vectordb_service):
        """测试工作流错误处理"""
        from workflow.graph_builder import ReviewGraph
        
        # 创建状态
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 创建图
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 模拟一个Agent失败
        async def failing_analysis():
            raise Exception("Test error")
        
        async def successful_analysis():
            return {"analysis": "Success", "issues": []}
        
        # 设置节点
        graph.nodes["static_analyst"].execute = failing_analysis
        graph.nodes["logic_reviewer"].execute = successful_analysis
        graph.nodes["security_expert"].execute = successful_analysis
        graph.nodes["synthesizer"].execute = successful_analysis
        
        # 执行工作流
        with pytest.raises(Exception, match="Test error"):
            await graph.execute()
    
    @pytest.mark.asyncio
    async def test_workflow_parallel_execution(self, mock_llm_service, mock_vectordb_service):
        """测试工作流并行执行"""
        from workflow.graph_builder import ReviewGraph
        
        # 创建状态
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 创建并行图
        builder = ReviewGraphBuilder(state)
        builder.settings = {"parallel_agents": True}
        graph = builder.build()
        
        # 执行时间记录
        import time
        
        async def slow_analysis(node_name):
            await asyncio.sleep(0.2)  # 模拟耗时操作
            return {"analysis": f"{node_name} complete", "issues": []}
        
        # 设置所有节点使用相同的慢速函数
        for node_name in ["static_analyst", "logic_reviewer", "security_expert"]:
            graph.nodes[node_name].execute = lambda n=node_name: slow_analysis(n)
        
        graph.nodes["synthesizer"].execute = lambda: {"summary": "Complete"}
        
        # 测量执行时间
        start_time = time.time()
        await graph.execute()
        end_time = time.time()
        
        # 并行执行应该比串行快
        execution_time = end_time - start_time
        assert execution_time < 0.6  # 应该小于3*0.2=0.6秒
    
    @pytest.mark.asyncio
    async def test_workflow_state_update(self, mock_llm_service, mock_vectordb_service):
        """测试工作流状态更新"""
        from workflow.graph_builder import ReviewGraph
        
        # 创建状态
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 创建图
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 记录状态变化
        state_updates = []
        
        def track_state_update():
            state_updates.append(state.status)
            return {"analysis": "Complete", "issues": []}
        
        # 设置节点执行函数
        for node_name in ["static_analyst", "logic_reviewer", "security_expert"]:
            graph.nodes[node_name].execute = track_state_update
        
        graph.nodes["synthesizer"].execute = track_state_update
        
        # 执行工作流
        await graph.execute()
        
        # 验证状态更新
        assert "pending" in state_updates or graph.state.status == "completed"
        assert state.get_completion_percentage() == 100
    
    @pytest.mark.asyncio
    async def test_workflow_cancellation(self, mock_llm_service, mock_vectordb_service):
        """测试工作流取消"""
        from workflow.graph_builder import ReviewGraph
        
        # 创建状态
        state = ReviewState(
            repo_name="test/repo",
            pr_number=123,
            pr_title="Test PR",
            diff="test diff"
        )
        
        # 创建图
        builder = ReviewGraphBuilder(state)
        graph = builder.build()
        
        # 可取消的执行函数
        cancelled = False
        
        async def cancellable_analysis():
            nonlocal cancelled
            await asyncio.sleep(0.1)
            cancelled = True
            return {"analysis": "Cancelled", "issues": []}
        
        async def long_running_analysis():
            await asyncio.sleep(10)  # 长时间运行
            return {"analysis": "Complete", "issues": []}
        
        # 设置节点
        graph.nodes["static_analyst"].execute = cancellable_analysis
        graph.nodes["logic_reviewer"].execute = long_running_analysis
        graph.nodes["security_expert"].execute = long_running_analysis
        graph.nodes["synthesizer"].execute = long_running_analysis
        
        # 执行并取消
        import asyncio
        
        async def execute_and_cancel():
            task = asyncio.create_task(graph.execute())
            await asyncio.sleep(0.05)  # 给第一个节点一点时间
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        await execute_and_cancel()
        
        # 验证取消状态
        assert cancelled or graph.state.status == "cancelled"