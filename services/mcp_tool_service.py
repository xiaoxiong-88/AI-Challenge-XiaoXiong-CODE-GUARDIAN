#!/usr/bin/env python3
"""
MCP工具集成服务
集成多种高价值的Model Context Protocol工具
"""

import asyncio
import json
import math
import os
import re
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MCPToolResult:
    """MCP工具结果数据结构"""
    tool_name: str
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


class MCPToolInterface(ABC):
    """MCP工具接口抽象类"""
    
    @abstractmethod
    async def execute(self, params: Dict[str, Any]) -> MCPToolResult:
        """执行工具"""
        pass
    
    @abstractmethod
    def get_tool_info(self) -> Dict[str, Any]:
        """获取工具信息"""
        pass
    
    @abstractmethod
    def validate_params(self, params: Dict[str, Any]) -> bool:
        """验证参数"""
        pass


class FileSystemScanner(MCPToolInterface):
    """文件系统扫描器"""
    
    def __init__(self):
        self.tool_name = "FileSystemScanner"
    
    async def execute(self, params: Dict[str, Any]) -> MCPToolResult:
        """执行文件系统扫描"""
        try:
            start_time = time.time()
            
            path = params.get("path", ".")
            recursive = params.get("recursive", True)
            file_types = params.get("file_types", ["py", "js", "java", "cpp", "c"])
            
            results = {
                "directories": [],
                "files": [],
                "total_files": 0,
                "total_size": 0,
                "file_types": {}
            }
            
            def scan_directory(current_path: str):
                try:
                    for item in os.listdir(current_path):
                        item_path = os.path.join(current_path, item)
                        
                        if os.path.isdir(item_path) and recursive:
                            results["directories"].append(item_path)
                            scan_directory(item_path)
                        elif os.path.isfile(item_path):
                            file_ext = os.path.splitext(item_path)[1][1:]
                            if file_ext in file_types:
                                file_size = os.path.getsize(item_path)
                                results["files"].append({
                                    "path": item_path,
                                    "size": file_size,
                                    "modified": datetime.fromtimestamp(os.path.getmtime(item_path)).isoformat()
                                })
                                
                                results["total_files"] += 1
                                results["total_size"] += file_size
                                
                                file_stats = results["file_types"].get(file_ext, {"count": 0, "total_size": 0})
                                file_stats["count"] += 1
                                file_stats["total_size"] += file_size
                                results["file_types"][file_ext] = file_stats
                
                except PermissionError:
                    pass
                except Exception as e:
                    logger.warning(f"扫描目录失败 {current_path}: {e}")
            
            scan_directory(path)
            
            execution_time = time.time() - start_time
            
            return MCPToolResult(
                tool_name=self.tool_name,
                success=True,
                result=results,
                execution_time=execution_time,
                metadata={"path": path, "recursive": recursive}
            )
            
        except Exception as e:
            return MCPToolResult(
                tool_name=self.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=0.0
            )
    
    def get_tool_info(self) -> Dict[str, Any]:
        return {
            "name": self.tool_name,
            "description": "扫描文件系统，获取文件和目录信息",
            "category": "file_system",
            "parameters": {
                "path": {"type": "string", "default": ".", "description": "扫描路径"},
                "recursive": {"type": "boolean", "default": True, "description": "是否递归扫描"},
                "file_types": {"type": "array", "default": ["py", "js", "java", "cpp", "c"], "description": "要扫描的文件类型"}
            }
        }
    
    def validate_params(self, params: Dict[str, Any]) -> bool:
        if "path" in params and not os.path.exists(params["path"]):
            return False
        if "recursive" in params and not isinstance(params["recursive"], bool):
            return False
        return True


class CodeMetricsAnalyzer(MCPToolInterface):
    """代码度量分析器"""
    
    def __init__(self):
        self.tool_name = "CodeMetricsAnalyzer"
    
    async def execute(self, params: Dict[str, Any]) -> MCPToolResult:
        """执行代码度量分析"""
        try:
            start_time = time.time()
            
            file_path = params.get("file_path", "")
            if not os.path.exists(file_path):
                return MCPToolResult(
                    tool_name=self.tool_name,
                    success=False,
                    result=None,
                    error="文件不存在",
                    execution_time=0.0
                )
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # 计算各种代码度量
            metrics = {
                "lines_of_code": len(content.splitlines()),
                "blank_lines": len([line for line in content.splitlines() if line.strip() == '']),
                "comment_lines": self._count_comment_lines(content, params.get("language", "python")),
                "complexity_score": self._calculate_complexity(content),
                "functions_count": len(self._extract_functions(content, params.get("language", "python"))),
                "classes_count": len(self._extract_classes(content, params.get("language", "python"))),
                "cyclomatic_complexity": self._calculate_cyclomatic_complexity(content),
                "maintainability_index": self._calculate_maintainability_index(
                    len(content.splitlines()), 
                    self._calculate_cyclomatic_complexity(content),
                    len(self._extract_functions(content, params.get("language", "python")))
                )
            }
            
            execution_time = time.time() - start_time
            
            return MCPToolResult(
                tool_name=self.tool_name,
                success=True,
                result=metrics,
                execution_time=execution_time,
                metadata={"file_path": file_path}
            )
            
        except Exception as e:
            return MCPToolResult(
                tool_name=self.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=0.0
            )
    
    def _count_comment_lines(self, content: str, language: str) -> int:
        """计算注释行数"""
        comment_patterns = {
            "python": [r'^\s*#', r'^\s*"""', r'^\s*\'\'\''],
            "javascript": [r'^\s*//', r'^\s*/\*', r'^\s*\*/'],
            "java": [r'^\s*//', r'^\s*/\*', r'^\s*\*/'],
            "cpp": [r'^\s*//', r'^\s*/\*', r'^\s*\*/'],
            "c": [r'^\s*//', r'^\s*/\*', r'^\s*\*/']
        }
        
        patterns = comment_patterns.get(language.lower(), comment_patterns["python"])
        comment_lines = 0
        
        for line in content.splitlines():
            for pattern in patterns:
                if re.match(pattern, line):
                    comment_lines += 1
                    break
        
        return comment_lines
    
    def _calculate_complexity(self, content: str) -> int:
        """计算代码复杂度"""
        complexity_keywords = ['if', 'elif', 'else', 'for', 'while', 'try', 'except', 'finally', 'with']
        complexity = 0
        
        for line in content.splitlines():
            line_lower = line.lower()
            for keyword in complexity_keywords:
                if keyword in line_lower and not line.strip().startswith('#'):
                    complexity += 1
        
        return complexity
    
    def _extract_functions(self, content: str, language: str) -> List[str]:
        """提取函数定义"""
        if language.lower() == "python":
            import ast
            try:
                tree = ast.parse(content)
                return [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
            except:
                return []
        else:
            # 简单的正则表达式匹配
            patterns = {
                "javascript": r'function\s+(\w+)|\b(\w+)\s*\(',
                "java": r'\b\w+\s+\w+\s*\([^)]*\)\s*[{}]',
                "cpp": r'\b\w+\s+\w+\s*\([^)]*\)\s*[{;]',
                "c": r'\b\w+\s+\w+\s*\([^)]*\)\s*[{;]'
            }
            
            pattern = patterns.get(language.lower(), patterns["javascript"])
            matches = re.findall(pattern, content)
            return [match[0] or match[1] for match in matches if match[0] or match[1]]
    
    def _extract_classes(self, content: str, language: str) -> List[str]:
        """提取类定义"""
        patterns = {
            "python": r'^\s*class\s+(\w+)',
            "javascript": r'^\s*(?:class|function)\s+(\w+)',
            "java": r'^\s*public\s+class\s+(\w+)|\s*class\s+(\w+)',
            "cpp": r'^\s*class\s+(\w+)',
            "c": r'^\s*typedef\s+.*\s+(\w+);'
        }
        
        pattern = patterns.get(language.lower(), patterns["python"])
        matches = re.findall(pattern, content, re.MULTILINE)
        return [match[0] for match in matches if match[0]]
    
    def _calculate_cyclomatic_complexity(self, content: str) -> int:
        """计算圈复杂度"""
        decision_keywords = ['if', 'elif', 'else', 'for', 'while', 'try', 'except', 'finally', 'case', 'default', '&&', '||']
        complexity = 1  # 基础复杂度
        
        for line in content.splitlines():
            line_lower = line.lower()
            for keyword in decision_keywords:
                if keyword in line_lower:
                    complexity += 1
        
        return complexity
    
    def _calculate_maintainability_index(self, loc: int, cc: int, functions: int) -> float:
        """计算可维护性指数"""
        if loc == 0:
            return 0.0
        
        # 简化的可维护性指数计算
        mi = 171 - 5.2 * math.log(loc) - 0.23 * cc - 16.2 * math.log(functions)
        return max(0, min(100, mi))
    
    def get_tool_info(self) -> Dict[str, Any]:
        return {
            "name": self.tool_name,
            "description": "分析代码质量度量指标",
            "category": "code_analysis",
            "parameters": {
                "file_path": {"type": "string", "required": True, "description": "代码文件路径"},
                "language": {"type": "string", "default": "python", "description": "编程语言"}
            }
        }
    
    def validate_params(self, params: Dict[str, Any]) -> bool:
        if "file_path" not in params or not os.path.exists(params["file_path"]):
            return False
        return True


class DocumentationGenerator(MCPToolInterface):
    """文档生成器"""
    
    def __init__(self):
        self.tool_name = "DocumentationGenerator"
    
    async def execute(self, params: Dict[str, Any]) -> MCPToolResult:
        """执行文档生成"""
        try:
            start_time = time.time()
            
            source_path = params.get("source_path", "")
            output_format = params.get("format", "markdown")
            include_toc = params.get("include_toc", True)
            
            if not os.path.exists(source_path):
                return MCPToolResult(
                    tool_name=self.tool_name,
                    success=False,
                    result=None,
                    error="源路径不存在",
                    execution_time=0.0
                )
            
            # 生成文档内容
            doc_content = await self._generate_documentation(
                source_path, output_format, include_toc
            )
            
            output_path = params.get("output_path", "")
            if output_path:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(doc_content)
            
            execution_time = time.time() - start_time
            
            return MCPToolResult(
                tool_name=self.tool_name,
                success=True,
                result={
                    "content": doc_content,
                    "output_format": output_format,
                    "file_count": len(self._find_code_files(source_path))
                },
                execution_time=execution_time,
                metadata={"source_path": source_path, "output_format": output_format}
            )
            
        except Exception as e:
            return MCPToolResult(
                tool_name=self.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=0.0
            )
    
    async def _generate_documentation(self, source_path: str, format: str, include_toc: bool) -> str:
        """生成文档内容"""
        code_files = self._find_code_files(source_path)
        doc_content = []
        
        if include_toc:
            doc_content.append("# 文档目录\n\n")
            doc_content.append("## 文件列表\n\n")
            for file_path in code_files:
                relative_path = os.path.relpath(file_path, source_path)
                doc_content.append(f"- [{relative_path}](#{relative_path.replace('/', '-')})\n")
            doc_content.append("\n")
        
        for file_path in code_files:
            relative_path = os.path.relpath(file_path, source_path)
            doc_content.append(f"\n## {relative_path}\n\n")
            
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                # 生成文件摘要
                doc_content.append("### 文件摘要\n\n")
                doc_content.append(f"- **文件路径**: `{relative_path}`\n")
                doc_content.append(f"- **文件大小**: {len(content)} 字符\n")
                doc_content.append(f"- **行数**: {len(content.splitlines())}\n")
                
                # 提取函数和类
                functions = self._extract_functions_from_content(content)
                classes = self._extract_classes_from_content(content)
                
                if classes:
                    doc_content.append("\n### 类定义\n\n")
                    for cls in classes:
                        doc_content.append(f"- `{cls}`\n")
                
                if functions:
                    doc_content.append("\n### 函数定义\n\n")
                    for func in functions:
                        doc_content.append(f"- `{func}`\n")
                
                # 代码片段
                doc_content.append("\n### 代码片段\n\n")
                doc_content.append("```python\n")
                # 只显示前20行
                lines = content.splitlines()[:20]
                doc_content.append("\n".join(lines))
                if len(content.splitlines()) > 20:
                    doc_content.append("\n\n... (更多代码)")
                doc_content.append("\n```\n")
                
            except Exception as e:
                doc_content.append(f"无法读取文件: {e}\n")
        
        return "".join(doc_content)
    
    def _find_code_files(self, path: str) -> List[str]:
        """查找代码文件"""
        code_files = []
        extensions = ['.py', '.js', '.java', '.cpp', '.c', '.ts', '.go', '.rs']
        
        for root, dirs, files in os.walk(path):
            for file in files:
                if any(file.endswith(ext) for ext in extensions):
                    code_files.append(os.path.join(root, file))
        
        return code_files
    
    def _extract_functions_from_content(self, content: str) -> List[str]:
        """从内容中提取函数"""
        return self._extract_functions(content, "python")
    
    def _extract_classes_from_content(self, content: str) -> List[str]:
        """从内容中提取类"""
        return self._extract_classes(content, "python")
    
    def get_tool_info(self) -> Dict[str, Any]:
        return {
            "name": self.tool_name,
            "description": "从代码生成文档",
            "category": "documentation",
            "parameters": {
                "source_path": {"type": "string", "required": True, "description": "源代码路径"},
                "format": {"type": "string", "default": "markdown", "description": "输出格式"},
                "include_toc": {"type": "boolean", "default": True, "description": "是否包含目录"},
                "output_path": {"type": "string", "description": "输出文件路径（可选）"}
            }
        }
    
    def validate_params(self, params: Dict[str, Any]) -> bool:
        if "source_path" not in params or not os.path.exists(params["source_path"]):
            return False
        return True


class MCPToolService:
    """MCP工具服务"""
    
    def __init__(self):
        self.tools = {}
        self._initialize_tools()
    
    def _initialize_tools(self):
        """初始化可用工具"""
        tool_classes = [
            FileSystemScanner,
            CodeMetricsAnalyzer,
            DocumentationGenerator
        ]
        
        for tool_class in tool_classes:
            try:
                tool_instance = tool_class()
                self.tools[tool_instance.tool_name] = tool_instance
                logger.info(f"MCP工具已加载: {tool_instance.tool_name}")
            except Exception as e:
                logger.error(f"加载MCP工具失败 {tool_class.__name__}: {e}")
    
    async def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> MCPToolResult:
        """执行指定工具"""
        if tool_name not in self.tools:
            return MCPToolResult(
                tool_name=tool_name,
                success=False,
                result=None,
                error=f"工具不存在: {tool_name}",
                execution_time=0.0
            )
        
        tool = self.tools[tool_name]
        
        if not tool.validate_params(params):
            return MCPToolResult(
                tool_name=tool_name,
                success=False,
                result=None,
                error="参数验证失败",
                execution_time=0.0
            )
        
        try:
            result = await tool.execute(params)
            return result
        except Exception as e:
            return MCPToolResult(
                tool_name=tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=0.0
            )
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表"""
        return [tool.get_tool_info() for tool in self.tools.values()]
    
    async def execute_multiple_tools(self, tool_configs: List[Dict[str, Any]]) -> List[MCPToolResult]:
        """并行执行多个工具"""
        tasks = []
        
        for config in tool_configs:
            tool_name = config.get("tool_name")
            params = config.get("params", {})
            tasks.append(self.execute_tool(tool_name, params))
        
        return await asyncio.gather(*tasks)
    
    def get_tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """获取工具信息"""
        if tool_name in self.tools:
            return self.tools[tool_name].get_tool_info()
        return None