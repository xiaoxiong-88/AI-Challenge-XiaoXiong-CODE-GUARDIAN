import pytest
from unittest.mock import Mock, patch, AsyncMock
import json

from agents.base_agent import BaseAgent
from agents.static_analyst import StaticAnalystAgent
from agents.logic_reviewer import LogicReviewerAgent
from agents.security_expert import SecurityExpertAgent
from agents.synthesizer import SynthesizerAgent


class TestBaseAgent:
    """测试基础Agent类"""
    
    def test_base_agent_initialization(self):
        """测试基础Agent初始化"""
        agent = BaseAgent("test_agent")
        assert agent.name == "test_agent"
        assert agent.llm_service is None
        assert agent.vectordb_service is None
    
    @pytest.mark.asyncio
    async def test_base_agent_analyze_not_implemented(self):
        """测试基础Agent抽象方法"""
        agent = BaseAgent("test_agent")
        with pytest.raises(NotImplementedError):
            await agent.analyze("test_code", "test_context")
    
    def test_base_agent_set_services(self):
        """测试设置服务"""
        agent = BaseAgent("test_agent")
        mock_llm = Mock()
        mock_vectordb = Mock()
        
        agent.set_services(mock_llm, mock_vectordb)
        assert agent.llm_service == mock_llm
        assert agent.vectordb_service == mock_vectordb


class TestStaticAnalyst:
    """测试静态分析智能体"""
    
    def test_static_analyst_initialization(self):
        """测试静态分析Agent初始化"""
        analyst = StaticAnalystAgent()
        assert analyst.name == "Static Analyst"
    
    @pytest.mark.asyncio
    async def test_static_analyst_analyze_syntax_error(self, mock_llm_service):
        """测试语法错误检测"""
        analyst = StaticAnalystAgent()
        analyst.set_services(mock_llm_service, Mock())
        
        code_with_error = '''
def missing_colon()
    return "test"
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": [
                {
                    "type": "syntax_error",
                    "description": "Missing colon in function definition",
                    "line": 2,
                    "suggestion": "Add colon after function signature"
                }
            ]
        })
        
        result = await analyst.analyze(code_with_error, {})
        result_dict = json.loads(result)
        
        assert "issues" in result_dict
        assert len(result_dict["issues"]) == 1
        assert result_dict["issues"][0]["type"] == "syntax_error"
    
    @pytest.mark.asyncio
    async def test_static_analyst_analyze_import_error(self, mock_llm_service):
        """测试导入错误检测"""
        analyst = StaticAnalystAgent()
        analyst.set_services(mock_llm_service, Mock())
        
        code_with_import_error = '''
import os
import sys
import unused_module

def test():
    pass
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": [
                {
                    "type": "unused_import",
                    "description": "Unused import detected",
                    "line": 3,
                    "suggestion": "Remove unused import"
                }
            ]
        })
        
        result = await analyst.analyze(code_with_import_error, {})
        result_dict = json.loads(result)
        
        assert "issues" in result_dict
        assert len(result_dict["issues"]) == 1
    
    @pytest.mark.asyncio
    async def test_static_analyst_analyze_clean_code(self, mock_llm_service):
        """测试干净代码分析"""
        analyst = StaticAnalystAgent()
        analyst.set_services(mock_llm_service, Mock())
        
        clean_code = '''
def test_function():
    """Test function"""
    return "Hello, World!"
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": []
        })
        
        result = await analyst.analyze(clean_code, {})
        result_dict = json.loads(result)
        
        assert "issues" in result_dict
        assert len(result_dict["issues"]) == 0


class TestLogicReviewer:
    """测试逻辑审查智能体"""
    
    def test_logic_reviewer_initialization(self):
        """测试逻辑审查Agent初始化"""
        reviewer = LogicReviewerAgent()
        assert reviewer.name == "Logic Reviewer"
    
    @pytest.mark.asyncio
    async def test_logic_reviewer_analyze_infinite_loop(self, mock_llm_service):
        """测试无限循环检测"""
        reviewer = LogicReviewerAgent()
        reviewer.set_services(mock_llm_service, Mock())
        
        code_with_loop = '''
def infinite_loop():
    while True:
        print("This will run forever")
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": [
                {
                    "type": "infinite_loop",
                    "description": "Infinite loop detected",
                    "line": 3,
                    "suggestion": "Add exit condition to loop"
                }
            ]
        })
        
        result = await reviewer.analyze(code_with_loop, {})
        result_dict = json.loads(result)
        
        assert "issues" in result_dict
        assert len(result_dict["issues"]) == 1
        assert result_dict["issues"][0]["type"] == "infinite_loop"
    
    @pytest.mark.asyncio
    async def test_logic_reviewer_analyze_performance_issue(self, mock_llm_service):
        """测试性能问题检测"""
        reviewer = LogicReviewerAgent()
        reviewer.set_services(mock_llm_service, Mock())
        
        inefficient_code = '''
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": [
                {
                    "type": "performance_issue",
                    "description": "Inefficient algorithm with O(n²) complexity",
                    "line": 2,
                    "suggestion": "Use more efficient algorithm like quicksort"
                }
            ]
        })
        
        result = await reviewer.analyze(inefficient_code, {})
        result_dict = json.loads(result)
        
        assert "issues" in result_dict
        assert len(result_dict["issues"]) == 1
    
    @pytest.mark.asyncio
    async def test_logic_reviewer_analyze_with_context(self, mock_llm_service, mock_vectordb_service):
        """测试带上下文的逻辑分析"""
        reviewer = LogicReviewerAgent()
        reviewer.set_services(mock_llm_service, mock_vectordb_service)
        
        code = '''
def calculate_total(items):
    total = 0
    for item in items:
        total += item
    return total
'''
        
        context = {
            "pr_description": "Optimize calculation performance",
            "similar_code": "def sum_list(lst): return sum(lst)"
        }
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": [
                {
                    "type": "optimization_opportunity",
                    "description": "Can be optimized using built-in sum function",
                    "line": 2,
                    "suggestion": "Use sum() function for better performance"
                }
            ]
        })
        
        result = await reviewer.analyze(code, context)
        result_dict = json.loads(result)
        
        assert "issues" in result_dict
        assert len(result_dict["issues"]) == 1


class TestSecurityExpert:
    """测试安全专家智能体"""
    
    def test_security_expert_initialization(self):
        """测试安全专家Agent初始化"""
        expert = SecurityExpertAgent()
        assert expert.name == "Security Expert"
    
    @pytest.mark.asyncio
    async def test_security_expert_analyze_sql_injection(self, mock_llm_service):
        """测试SQL注入检测"""
        expert = SecurityExpertAgent()
        expert.set_services(mock_llm_service, Mock())
        
        vulnerable_code = '''
def get_user(username):
    query = f"SELECT * FROM users WHERE username = '{username}'"
    return execute_query(query)
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "vulnerabilities": [
                {
                    "severity": "high",
                    "type": "sql_injection",
                    "description": "Potential SQL injection vulnerability",
                    "line": 3,
                    "suggestion": "Use parameterized queries"
                }
            ]
        })
        
        result = await expert.analyze(vulnerable_code, {})
        result_dict = json.loads(result)
        
        assert "vulnerabilities" in result_dict
        assert len(result_dict["vulnerabilities"]) == 1
        assert result_dict["vulnerabilities"][0]["severity"] == "high"
    
    @pytest.mark.asyncio
    async def test_security_expert_analyze_hardcoded_secrets(self, mock_llm_service):
        """测试硬编码密钥检测"""
        expert = SecurityExpertAgent()
        expert.set_services(mock_llm_service, Mock())
        
        code_with_secrets = '''
def connect_to_api():
    api_key = "sk-1234567890abcdef"
    password = "hardcoded_password"
    # Connect to API
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "vulnerabilities": [
                {
                    "severity": "medium",
                    "type": "hardcoded_secret",
                    "description": "Hardcoded API key detected",
                    "line": 3,
                    "suggestion": "Move to environment variables"
                },
                {
                    "severity": "medium",
                    "type": "hardcoded_secret",
                    "description": "Hardcoded password detected",
                    "line": 4,
                    "suggestion": "Move to environment variables"
                }
            ]
        })
        
        result = await expert.analyze(code_with_secrets, {})
        result_dict = json.loads(result)
        
        assert "vulnerabilities" in result_dict
        assert len(result_dict["vulnerabilities"]) == 2
    
    @pytest.mark.asyncio
    async def test_security_expert_analyze_xss_vulnerability(self, mock_llm_service):
        """测试XSS漏洞检测"""
        expert = SecurityExpertAgent()
        expert.set_services(mock_llm_service, Mock())
        
        vulnerable_code = '''
def render_user_input(user_input):
    return f"<div>{user_input}</div>"
'''
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "vulnerabilities": [
                {
                    "severity": "high",
                    "type": "xss",
                    "description": "Cross-site scripting vulnerability",
                    "line": 3,
                    "suggestion": "Use HTML escaping"
                }
            ]
        })
        
        result = await expert.analyze(vulnerable_code, {})
        result_dict = json.loads(result)
        
        assert "vulnerabilities" in result_dict
        assert len(result_dict["vulnerabilities"]) == 1


class TestSynthesizer:
    """测试合成器智能体"""
    
    def test_synthesizer_initialization(self):
        """测试合成器Agent初始化"""
        synthesizer = SynthesizerAgent()
        assert synthesizer.name == "Synthesizer"
    
    @pytest.mark.asyncio
    async def test_synthesizer_synthesize_results(self, mock_llm_service):
        """测试结果合成"""
        synthesizer = SynthesizerAgent()
        synthesizer.set_services(mock_llm_service, Mock())
        
        agent_results = {
            "static_analyst": {
                "issues": [
                    {
                        "type": "syntax_error",
                        "description": "Missing colon",
                        "line": 2,
                        "severity": "high"
                    }
                ]
            },
            "logic_reviewer": {
                "issues": [
                    {
                        "type": "performance_issue",
                        "description": "Inefficient algorithm",
                        "line": 5,
                        "severity": "medium"
                    }
                ]
            },
            "security_expert": {
                "vulnerabilities": [
                    {
                        "type": "sql_injection",
                        "description": "SQL injection",
                        "line": 10,
                        "severity": "high"
                    }
                ]
            }
        }
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "summary": "Code review completed with multiple issues found",
            "total_issues": 3,
            "critical_issues": 2,
            "recommendations": [
                "Fix syntax errors first",
                "Address security vulnerabilities",
                "Optimize performance"
            ]
        })
        
        result = await synthesizer.synthesize(agent_results, {})
        result_dict = json.loads(result)
        
        assert "summary" in result_dict
        assert "total_issues" in result_dict
        assert "critical_issues" in result_dict
        assert "recommendations" in result_dict
        assert result_dict["total_issues"] == 3
        assert result_dict["critical_issues"] == 2
    
    @pytest.mark.asyncio
    async def test_synthesizer_empty_results(self, mock_llm_service):
        """测试空结果合成"""
        synthesizer = SynthesizerAgent()
        synthesizer.set_services(mock_llm_service, Mock())
        
        agent_results = {}
        
        mock_llm_service.generate_response.return_value = json.dumps({
            "summary": "No issues found in the code",
            "total_issues": 0,
            "critical_issues": 0,
            "recommendations": ["Code looks good, no changes needed"]
        })
        
        result = await synthesizer.synthesize(agent_results, {})
        result_dict = json.loads(result)
        
        assert "summary" in result_dict
        assert result_dict["total_issues"] == 0
        assert result_dict["critical_issues"] == 0


@pytest.mark.agent
class TestAgentIntegration:
    """测试Agent集成"""
    
    @pytest.mark.asyncio
    async def test_multiple_agents_parallel_execution(self, mock_llm_service, mock_vectordb_service):
        """测试多Agent并行执行"""
        code = '''
def test_function():
    return "Hello, World!"
'''
        
        context = {"pr_description": "Test PR"}
        
        # 创建多个Agent
        agents = [
            StaticAnalystAgent(),
            LogicReviewerAgent(),
            SecurityExpertAgent()
        ]
        
        # 设置服务
        for agent in agents:
            agent.set_services(mock_llm_service, mock_vectordb_service)
        
        # 模拟LLM响应
        mock_llm_service.generate_response.return_value = json.dumps({
            "issues": [],
            "vulnerabilities": []
        })
        
        # 并行执行所有Agent
        import asyncio
        tasks = []
        for agent in agents:
            task = asyncio.create_task(agent.analyze(code, context))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        
        # 验证结果
        assert len(results) == 3
        for result in results:
            result_dict = json.loads(result)
            assert "issues" in result_dict or "vulnerabilities" in result_dict
    
    @pytest.mark.asyncio
    async def test_synthesizer_with_real_agent_results(self, mock_llm_service, mock_vectordb_service):
        """测试合成器处理真实Agent结果"""
        # 创建Agent并获取结果
        static_analyst = StaticAnalyst()
        security_expert = SecurityExpert()
        synthesizer = Synthesizer()
        
        # 设置服务
        for agent in [static_analyst, security_expert, synthesizer]:
            agent.set_services(mock_llm_service, mock_vectordb_service)
        
        # 模拟Agent分析结果
        mock_llm_service.generate_response.side_effect = [
            # Static Analyst response
            json.dumps({
                "issues": [
                    {
                        "type": "unused_import",
                        "description": "Unused import",
                        "line": 1,
                        "severity": "low"
                    }
                ]
            }),
            # Security Expert response
            json.dumps({
                "vulnerabilities": [
                    {
                        "type": "sql_injection",
                        "description": "SQL injection",
                        "line": 5,
                        "severity": "high"
                    }
                ]
            }),
            # Synthesizer response
            json.dumps({
                "summary": "Code review completed",
                "total_issues": 2,
                "critical_issues": 1,
                "recommendations": ["Fix security issues first"]
            })
        ]
        
        # 执行分析
        code = "import os\nquery = f'SELECT * FROM users WHERE id = {user_id}'"
        context = {}
        
        static_result = await static_analyst.analyze(code, context)
        security_result = await security_expert.analyze(code, context)
        
        agent_results = {
            "static_analyst": json.loads(static_result),
            "security_expert": json.loads(security_result)
        }
        
        # 合成结果
        final_result = await synthesizer.synthesize(agent_results, context)
        final_dict = json.loads(final_result)
        
        assert "summary" in final_dict
        assert final_dict["total_issues"] == 2
        assert final_dict["critical_issues"] == 1