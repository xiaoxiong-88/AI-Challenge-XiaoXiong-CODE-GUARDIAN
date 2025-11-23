import pytest
from unittest.mock import Mock, patch, mock_open
import json
import logging
import tempfile
import os
from datetime import datetime

from utils.logger import setup_logger, get_logger
from utils.parser import parse_diff, extract_function_names, extract_imports
from utils.prompt_builder import build_prompt, build_analysis_prompt, build_security_prompt


class TestLogger:
    """测试日志工具"""
    
    def test_setup_logger_default(self):
        """测试默认日志设置"""
        logger = setup_logger("test_logger")
        
        assert logger.name == "test_logger"
        assert logger.level == logging.INFO
        assert len(logger.handlers) > 0
    
    def test_setup_logger_with_level(self):
        """测试自定义日志级别"""
        logger = setup_logger("test_logger_debug", level=logging.DEBUG)
        
        assert logger.level == logging.DEBUG
    
    def test_setup_logger_with_file(self, temp_directory):
        """测试文件日志"""
        log_file = os.path.join(temp_directory, "test.log")
        logger = setup_logger("test_file_logger", log_file=log_file)
        
        # 记录日志
        logger.info("Test message")
        
        # 验证文件存在
        assert os.path.exists(log_file)
        
        # 验证文件内容
        with open(log_file, 'r') as f:
            content = f.read()
            assert "Test message" in content
    
    def test_get_logger_existing(self):
        """测试获取已存在的日志器"""
        # 创建日志器
        setup_logger("existing_logger")
        
        # 获取日志器
        logger = get_logger("existing_logger")
        
        assert logger.name == "existing_logger"
    
    def test_get_logger_new(self):
        """测试获取新日志器"""
        logger = get_logger("new_logger")
        
        assert logger.name == "new_logger"
        assert logger.level == logging.INFO
    
    def test_logger_json_format(self, temp_directory):
        """测试JSON格式日志"""
        log_file = os.path.join(temp_directory, "test.json.log")
        logger = setup_logger("json_logger", log_file=log_file, format_type="json")
        
        # 记录结构化日志
        logger.info("Test message", extra={"key": "value"})
        
        # 验证JSON格式
        with open(log_file, 'r') as f:
            content = f.read()
            assert "key" in content
            assert "value" in content
    
    def test_logger_error_handling(self, temp_directory):
        """测试日志错误处理"""
        # 无效的日志文件路径
        invalid_path = "/invalid/path/test.log"
        logger = setup_logger("error_logger", log_file=invalid_path)
        
        # 应该不会抛出异常，而是使用默认处理
        logger.info("Test message")
        
        # 日志器仍然可以工作
        assert logger is not None


class TestParser:
    """测试解析工具"""
    
    def test_parse_diff_basic(self):
        """测试基本差异解析"""
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,3 +1,3 @@
 def old_function():
-    return "old"
+    return "new"
     pass
'''
        result = parse_diff(diff_content)
        
        assert len(result) == 1
        assert result[0]['file'] == 'test.py'
        assert 'def old_function():' in result[0]['removed']
        assert 'def new_function():' in result[0]['added']
        assert result[0]['old_start'] == 1
        assert result[0]['new_start'] == 1
    
    def test_parse_diff_multiple_files(self):
        """测试多文件差异解析"""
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
        result = parse_diff(diff_content)
        
        assert len(result) == 2
        assert result[0]['file'] == 'file1.py'
        assert result[1]['file'] == 'file2.py'
        assert 'old1' in result[0]['removed']
        assert 'new1' in result[0]['added']
        assert 'old2' in result[1]['removed']
        assert 'new2' in result[1]['added']
    
    def test_parse_diff_empty(self):
        """测试空差异解析"""
        result = parse_diff("")
        assert result == []
    
    def test_parse_diff_invalid_format(self):
        """测试无效格式差异"""
        invalid_diff = "This is not a valid diff"
        result = parse_diff(invalid_diff)
        assert result == []
    
    def test_parse_diff_with_hunks(self):
        """测试带块的差异解析"""
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,3 +1,3 @@
 def func1():
-    old1
+    new1
     pass
@@ -10,3 +10,3 @@
 def func2():
-    old2
+    new2
     pass
'''
        result = parse_diff(diff_content)
        
        assert len(result) == 1
        assert result[0]['file'] == 'test.py'
        assert 'def func1():' in result[0]['removed']
        assert 'def func2():' in result[0]['removed']
        assert 'new1' in result[0]['added']
        assert 'new2' in result[0]['added']
    
    def test_extract_function_names(self):
        """测试提取函数名"""
        code = '''
def function1():
    pass

class TestClass:
    def method1(self):
        pass
    
    @staticmethod
    def static_method():
        pass

async def async_function():
    pass
'''
        functions = extract_function_names(code)
        
        expected = ['function1', 'method1', 'static_method', 'async_function']
        for func in expected:
            assert func in functions
    
    def test_extract_function_names_empty(self):
        """测试空代码的函数名提取"""
        functions = extract_function_names("")
        assert functions == []
    
    def test_extract_function_names_no_functions(self):
        """测试无函数代码"""
        code = '''
# This is a comment
import os
import sys
'''
        functions = extract_function_names(code)
        assert functions == []
    
    def test_extract_imports(self):
        """测试提取导入"""
        code = '''
import os
import sys
from datetime import datetime
from typing import List, Dict
import numpy as np
import pandas as pd
'''
        imports = extract_imports(code)
        
        expected_imports = ['os', 'sys', 'datetime', 'List', 'Dict', 'numpy', 'pandas']
        for imp in expected_imports:
            assert imp in imports
    
    def test_extract_imports_empty(self):
        """测试空代码的导入提取"""
        imports = extract_imports("")
        assert imports == []
    
    def test_extract_imports_no_imports(self):
        """测试无导入代码"""
        code = '''
def function():
    pass

x = 1 + 2
'''
        imports = extract_imports(code)
        assert imports == []
    
    def test_extract_imports_complex(self):
        """测试复杂导入"""
        code = '''
import os, sys
from datetime import datetime, timedelta
from typing import List as L, Dict as D
import numpy as np
from .local_module import local_func
'''
        imports = extract_imports(code)
        
        expected_imports = ['os', 'sys', 'datetime', 'timedelta', 'List', 'Dict', 'numpy', 'local_module', 'local_func']
        for imp in expected_imports:
            assert imp in imports
    
    def test_parse_diff_with_line_numbers(self):
        """测试带行号的差异解析"""
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -5,6 +5,6 @@
 def existing_function():
     pass
 
-def old_function():
+def new_function():
-    return "old"
+    return "new"
     pass
'''
        result = parse_diff(diff_content)
        
        assert len(result) == 1
        assert result[0]['file'] == 'test.py'
        assert result[0]['old_start'] == 5
        assert result[0]['new_start'] == 5
        assert 'def old_function():' in result[0]['removed']
        assert 'def new_function():' in result[0]['added']
    
    def test_parse_diff_with_new_file(self):
        """测试新文件差异解析"""
        diff_content = '''diff --git a/new_file.py b/new_file.py
new file mode 100644
--- /dev/null
+++ b/new_file.py
@@ -0,0 +1,3 @@
+def new_function():
+    return "new"
+    pass
'''
        result = parse_diff(diff_content)
        
        assert len(result) == 1
        assert result[0]['file'] == 'new_file.py'
        assert result[0]['removed'] == ''
        assert 'def new_function():' in result[0]['added']
    
    def test_parse_diff_with_deleted_file(self):
        """测试删除文件差异解析"""
        diff_content = '''diff --git a/deleted_file.py b/deleted_file.py
deleted file mode 100644
--- a/deleted_file.py
+++ /dev/null
@@ -1,3 +0,0 @@
-def old_function():
-    return "old"
-    pass
'''
        result = parse_diff(diff_content)
        
        assert len(result) == 1
        assert result[0]['file'] == 'deleted_file.py'
        assert 'def old_function():' in result[0]['removed']
        assert result[0]['added'] == ''


class TestPromptBuilder:
    """测试提示词构建工具"""
    
    def test_build_prompt_basic(self):
        """测试基本提示词构建"""
        template = "Analyze the following code: {code}"
        variables = {"code": "def test(): pass"}
        
        prompt = build_prompt(template, variables)
        
        assert prompt == "Analyze the following code: def test(): pass"
    
    def test_build_prompt_multiple_variables(self):
        """测试多变量提示词构建"""
        template = "Review {code} for {issue_type} issues"
        variables = {"code": "def test(): pass", "issue_type": "security"}
        
        prompt = build_prompt(template, variables)
        
        assert prompt == "Review def test(): pass for security issues"
    
    def test_build_prompt_missing_variable(self):
        """测试缺失变量处理"""
        template = "Analyze {code} and {context}"
        variables = {"code": "def test(): pass"}
        
        prompt = build_prompt(template, variables)
        
        # 缺失变量应该被替换为空
        assert prompt == "Analyze def test(): pass and "
    
    def test_build_prompt_empty_template(self):
        """测试空模板"""
        template = ""
        variables = {"code": "def test(): pass"}
        
        prompt = build_prompt(template, variables)
        
        assert prompt == ""
    
    def test_build_prompt_no_variables(self):
        """测试无变量模板"""
        template = "Please analyze the code"
        variables = {}
        
        prompt = build_prompt(template, variables)
        
        assert prompt == "Please analyze the code"
    
    def test_build_analysis_prompt(self):
        """测试分析提示词构建"""
        code = "def test(): pass"
        context = {"type": "static_analysis"}
        
        prompt = build_analysis_prompt(code, context)
        
        assert "def test(): pass" in prompt
        assert "static_analysis" in prompt
        assert "Please analyze the following code" in prompt
    
    def test_build_analysis_prompt_with_context(self):
        """测试带上下文的分析提示词构建"""
        code = "def test(): pass"
        context = {
            "type": "logic_analysis",
            "pr_description": "Optimize performance",
            "similar_code": "def optimized(): return result"
        }
        
        prompt = build_analysis_prompt(code, context)
        
        assert "def test(): pass" in prompt
        assert "logic_analysis" in prompt
        assert "Optimize performance" in prompt
        assert "optimized(): return result" in prompt
    
    def test_build_analysis_prompt_empty_code(self):
        """测试空代码分析提示词"""
        code = ""
        context = {"type": "static_analysis"}
        
        prompt = build_analysis_prompt(code, context)
        
        assert "static_analysis" in prompt
        assert "empty code" in prompt.lower()
    
    def test_build_security_prompt_basic(self):
        """测试基本安全提示词构建"""
        code = "query = f'SELECT * FROM users WHERE id = {user_id}'"
        
        prompt = build_security_prompt(code)
        
        assert "query = f'SELECT * FROM users WHERE id = {user_id}'" in prompt
        assert "security" in prompt.lower()
        assert "vulnerability" in prompt.lower()
    
    def test_build_security_prompt_with_context(self):
        """测试带上下文的安全提示词构建"""
        code = "query = f'SELECT * FROM users WHERE id = {user_id}'"
        context = {
            "framework": "django",
            "database": "postgresql",
            "owasp_top_10": True
        }
        
        prompt = build_security_prompt(code, context)
        
        assert "query = f'SELECT * FROM users WHERE id = {user_id}'" in prompt
        assert "django" in prompt
        assert "postgresql" in prompt
        assert "OWASP" in prompt
    
    def test_build_security_prompt_empty_code(self):
        """测试空代码安全提示词"""
        code = ""
        
        prompt = build_security_prompt(code)
        
        assert "security" in prompt.lower()
        assert "empty code" in prompt.lower()
    
    def test_build_prompt_with_special_characters(self):
        """测试特殊字符处理"""
        template = "Process: {input}"
        variables = {"input": "Code with \\backslash\\ and \"quotes\" and \n newlines"}
        
        prompt = build_prompt(template, variables)
        
        assert "Process: Code with \\backslash\\ and \"quotes\" and \n newlines" == prompt
    
    def test_build_prompt_with_long_content(self):
        """测试长内容处理"""
        long_code = "def test():\n" + "    pass\n" * 1000
        template = "Analyze: {code}"
        variables = {"code": long_code}
        
        prompt = build_prompt(template, variables)
        
        assert long_code in prompt
        assert len(prompt) > 10000
    
    def test_build_prompt_with_html_content(self):
        """测试HTML内容处理"""
        template = "Review: {content}"
        variables = {"content": "<div>HTML content</div>"}
        
        prompt = build_prompt(template, variables)
        
        assert "<div>HTML content</div>" in prompt
    
    def test_build_prompt_with_json_content(self):
        """测试JSON内容处理"""
        template = "Process: {data}"
        variables = {"data": '{"key": "value", "number": 123}'}
        
        prompt = build_prompt(template, variables)
        
        assert '{"key": "value", "number": 123}' in prompt


@pytest.mark.utils
class TestUtilsIntegration:
    """测试工具集成"""
    
    def test_parser_and_logger_integration(self, temp_directory):
        """测试解析器和日志器集成"""
        log_file = os.path.join(temp_directory, "parser_test.log")
        logger = setup_logger("parser_test", log_file=log_file)
        
        # 解析差异并记录日志
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1 +1 @@
-old
+new
'''
        result = parse_diff(diff_content)
        
        logger.info(f"Parsed {len(result)} files from diff")
        
        # 验证日志文件
        with open(log_file, 'r') as f:
            content = f.read()
            assert "Parsed 1 files from diff" in content
    
    def test_parser_and_prompt_builder_integration(self):
        """测试解析器和提示词构建器集成"""
        diff_content = '''diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -1,3 +1,3 @@
-def old_func():
-    return "old"
+def new_func():
+    return "new"
'''
        
        # 解析差异
        parsed_diff = parse_diff(diff_content)
        
        # 构建提示词
        for diff in parsed_diff:
            prompt = build_analysis_prompt(diff['added'], {"type": "static_analysis"})
            
            assert "def new_func():" in prompt
            assert "return \"new\"" in prompt
            assert "static_analysis" in prompt
    
    def test_full_utils_workflow(self, temp_directory):
        """测试完整工具工作流程"""
        log_file = os.path.join(temp_directory, "full_workflow.log")
        logger = setup_logger("full_workflow", log_file=log_file)
        
        # 1. 解析代码差异
        diff_content = '''diff --git a/secure.py b/secure.py
--- a/secure.py
+++ b/secure.py
@@ -1,3 +1,3 @@
-query = "SELECT * FROM users WHERE id = " + user_id
+query = "SELECT * FROM users WHERE id = %s"
'''
        
        logger.info("Starting diff parsing")
        parsed_diff = parse_diff(diff_content)
        logger.info(f"Parsed {len(parsed_diff)} files")
        
        # 2. 提取函数名和导入
        for diff in parsed_diff:
            functions = extract_function_names(diff['added'])
            imports = extract_imports(diff['added'])
            
            logger.info(f"Found functions: {functions}")
            logger.info(f"Found imports: {imports}")
        
        # 3. 构建安全分析提示词
        for diff in parsed_diff:
            security_prompt = build_security_prompt(diff['added'], {
                "framework": "django",
                "owasp_top_10": True
            })
            
            logger.info("Built security analysis prompt")
            
            assert "django" in security_prompt
            assert "OWASP" in security_prompt
            assert "SELECT * FROM users WHERE id = %s" in security_prompt
        
        # 验证日志文件
        with open(log_file, 'r') as f:
            content = f.read()
            assert "Starting diff parsing" in content
            assert "Parsed 1 files" in content
            assert "Built security analysis prompt" in content
    
    def test_error_handling_integration(self, temp_directory):
        """测试错误处理集成"""
        log_file = os.path.join(temp_directory, "error_handling.log")
        logger = setup_logger("error_handling", log_file=log_file)
        
        # 测试无效差异解析
        invalid_diff = "This is not a valid diff"
        result = parse_diff(invalid_diff)
        
        logger.warning(f"Failed to parse diff, result: {result}")
        
        # 测试空代码提示词构建
        empty_prompt = build_analysis_prompt("", {})
        logger.info(f"Built prompt for empty code: {empty_prompt}")
        
        # 验证日志
        with open(log_file, 'r') as f:
            content = f.read()
            assert "Failed to parse diff" in content
            assert "Built prompt for empty code" in content
    
    def test_performance_integration(self):
        """测试性能集成"""
        import time
        
        # 大量代码处理
        large_diff = '''diff --git a/large.py b/large.py
--- a/large.py
+++ b/large.py
@@ -1,1000 +1,1000 @@
'''
        
        # 添加大量代码行
        for i in range(1000):
            large_diff += f"-old_line_{i}\n"
            large_diff += f"+new_line_{i}\n"
        
        # 测量解析时间
        start_time = time.time()
        result = parse_diff(large_diff)
        parse_time = time.time() - start_time
        
        # 测量提示词构建时间
        start_time = time.time()
        if result:
            prompt = build_analysis_prompt(result[0]['added'], {"type": "performance_test"})
        build_time = time.time() - start_time
        
        # 验证性能
        assert parse_time < 1.0  # 解析应该在1秒内完成
        assert build_time < 0.1  # 提示词构建应该在0.1秒内完成