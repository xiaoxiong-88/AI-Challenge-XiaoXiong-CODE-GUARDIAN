#!/usr/bin/env python3
"""
传统代码扫描工具集成服务
集成多种静态代码分析工具，提供统一的接口
"""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ScanResult:
    """扫描结果数据结构"""
    tool_name: str
    file_path: str
    line_number: int
    message: str
    severity: str  # "low", "medium", "high", "critical"
    rule_id: str
    category: str
    suggestion: str = ""
    code_snippet: str = ""


class ScannerInterface(ABC):
    """扫描器接口抽象类"""
    
    @abstractmethod
    def scan_file(self, file_path: str, code_content: str = "") -> List[ScanResult]:
        """扫描单个文件"""
        pass
    
    @abstractmethod
    def scan_directory(self, directory_path: str) -> List[ScanResult]:
        """扫描整个目录"""
        pass
    
    @abstractmethod
    def get_tool_name(self) -> str:
        """获取工具名称"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查工具是否可用"""
        pass


class PythonASTScanner(ScannerInterface):
    """Python AST扫描器（内置，无需外部依赖）"""
    
    def __init__(self):
        self.tool_name = "PythonAST"
        self.rules = self._load_rules()
    
    def _load_rules(self) -> Dict[str, Dict]:
        """加载AST分析规则"""
        return {
            "unused_import": {
                "severity": "low",
                "category": "code_quality",
                "message": "未使用的导入"
            },
            "bare_except": {
                "severity": "medium", 
                "category": "error_handling",
                "message": "使用裸露的except语句"
            },
            "hardcoded_password": {
                "severity": "high",
                "category": "security",
                "message": "检测到硬编码的密码或敏感信息"
            },
            "sql_injection": {
                "severity": "critical",
                "category": "security", 
                "message": "潜在的SQL注入风险"
            },
            "infinite_loop": {
                "severity": "high",
                "category": "logic",
                "message": "可能的无限循环"
            }
        }
    
    def scan_file(self, file_path: str, code_content: str = "") -> List[ScanResult]:
        """扫描Python文件"""
        results = []
        
        try:
            if not code_content:
                with open(file_path, 'r', encoding='utf-8') as f:
                    code_content = f.read()
            
            # 解析AST
            tree = ast.parse(code_content, filename=file_path)
            
            # 执行各种检查
            results.extend(self._check_unused_imports(tree, file_path))
            results.extend(self._check_bare_except(tree, file_path))
            results.extend(self._check_hardcoded_secrets(tree, file_path, code_content))
            results.extend(self._check_sql_injection(tree, file_path, code_content))
            results.extend(self._check_infinite_loops(tree, file_path))
            
        except SyntaxError as e:
            results.append(ScanResult(
                tool_name=self.tool_name,
                file_path=file_path,
                line_number=e.lineno or 1,
                message=f"语法错误: {e.msg}",
                severity="high",
                rule_id="syntax_error",
                category="syntax"
            ))
        except Exception as e:
            logger.error(f"AST扫描失败 {file_path}: {e}")
        
        return results
    
    def _check_unused_imports(self, tree: ast.AST, file_path: str) -> List[ScanResult]:
        """检查未使用的导入"""
        results = []
        imported_names = set()
        used_names = set()
        
        # 收集导入的名称
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_names.add(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    imported_names.add(alias.name)
        
        # 收集使用的名称
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                used_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                # 处理属性访问
                if isinstance(node.value, ast.Name):
                    used_names.add(node.value.id)
        
        # 检查未使用的导入
        for imported in imported_names:
            if imported not in used_names:
                results.append(ScanResult(
                    tool_name=self.tool_name,
                    file_path=file_path,
                    line_number=1,  # AST不提供导入行号
                    message=f"未使用的导入: {imported}",
                    severity=self.rules["unused_import"]["severity"],
                    rule_id="unused_import",
                    category=self.rules["unused_import"]["category"],
                    suggestion=f"删除未使用的导入: {imported}"
                ))
        
        return results
    
    def _check_bare_except(self, tree: ast.AST, file_path: str) -> List[ScanResult]:
        """检查裸露的except语句"""
        results = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    results.append(ScanResult(
                        tool_name=self.tool_name,
                        file_path=file_path,
                        line_number=node.lineno,
                        message="使用裸露的except语句",
                        severity=self.rules["bare_except"]["severity"],
                        rule_id="bare_except",
                        category=self.rules["bare_except"]["category"],
                        suggestion="指定具体的异常类型，如 except Exception:"
                    ))
        
        return results
    
    def _check_hardcoded_secrets(self, tree: ast.AST, file_path: str, code_content: str) -> List[ScanResult]:
        """检查硬编码的敏感信息"""
        results = []
        
        # 检查字符串赋值
        secret_patterns = [
            r'password\s*=\s*["\'][^"\']{4,}["\']',
            r'api_key\s*=\s*["\'][^"\']{10,}["\']',
            r'secret\s*=\s*["\'][^"\']{8,}["\']',
            r'token\s*=\s*["\'][^"\']{10,}["\']'
        ]
        
        for i, line in enumerate(code_content.split('\n'), 1):
            for pattern in secret_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    results.append(ScanResult(
                        tool_name=self.tool_name,
                        file_path=file_path,
                        line_number=i,
                        message="检测到硬编码的敏感信息",
                        severity=self.rules["hardcoded_password"]["severity"],
                        rule_id="hardcoded_password",
                        category=self.rules["hardcoded_password"]["category"],
                        suggestion="使用环境变量或配置文件存储敏感信息",
                        code_snippet=line.strip()
                    ))
        
        return results
    
    def _check_sql_injection(self, tree: ast.AST, file_path: str, code_content: str) -> List[ScanResult]:
        """检查SQL注入风险"""
        results = []
        
        # 检查字符串拼接的SQL查询
        sql_patterns = [
            r'select\s+.*\+.*',
            r'insert\s+into.*\+.*',
            r'update.*\+.*',
            r'delete.*\+.*',
            r'execute\s*\(.*f["\'].*\{.*\}.*["\']'
        ]
        
        for i, line in enumerate(code_content.split('\n'), 1):
            line_lower = line.lower()
            for pattern in sql_patterns:
                if re.search(pattern, line_lower):
                    results.append(ScanResult(
                        tool_name=self.tool_name,
                        file_path=file_path,
                        line_number=i,
                        message="潜在的SQL注入风险",
                        severity=self.rules["sql_injection"]["severity"],
                        rule_id="sql_injection",
                        category=self.rules["sql_injection"]["category"],
                        suggestion="使用参数化查询或ORM框架",
                        code_snippet=line.strip()
                    ))
        
        return results
    
    def _check_infinite_loops(self, tree: ast.AST, file_path: str) -> List[ScanResult]:
        """检查可能的无限循环"""
        results = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.While):
                # 检查while True循环
                if isinstance(node.test, ast.Constant) and node.test.value is True:
                    # 检查是否有break语句
                    has_break = False
                    for child in ast.walk(node):
                        if isinstance(child, ast.Break):
                            has_break = True
                            break
                    
                    if not has_break:
                        results.append(ScanResult(
                            tool_name=self.tool_name,
                            file_path=file_path,
                            line_number=node.lineno,
                            message="可能的无限循环 (while True without break)",
                            severity=self.rules["infinite_loop"]["severity"],
                            rule_id="infinite_loop",
                            category=self.rules["infinite_loop"]["category"],
                            suggestion="添加循环终止条件或break语句"
                        ))
        
        return results
    
    def scan_directory(self, directory_path: str) -> List[ScanResult]:
        """扫描Python目录"""
        results = []
        
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    results.extend(self.scan_file(file_path))
        
        return results
    
    def get_tool_name(self) -> str:
        return self.tool_name
    
    def is_available(self) -> bool:
        return True  # 内置工具，总是可用


class ESLintScanner(ScannerInterface):
    """ESLint扫描器（JavaScript/TypeScript）"""
    
    def __init__(self):
        self.tool_name = "ESLint"
        self.executable = "eslint"
    
    def scan_file(self, file_path: str, code_content: str = "") -> List[ScanResult]:
        """使用ESLint扫描文件"""
        results = []
        
        if not self.is_available():
            logger.warning(f"ESLint不可用，跳过扫描: {file_path}")
            return results
        
        try:
            # 运行ESLint
            cmd = [self.executable, '--format', 'json', file_path]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # 解析JSON输出
                try:
                    eslint_output = json.loads(result.stdout)
                    
                    for file_result in eslint_output:
                        for message in file_result.get('messages', []):
                            scan_result = ScanResult(
                                tool_name=self.tool_name,
                                file_path=file_result.get('filePath', file_path),
                                line_number=message.get('line', 1),
                                message=message.get('message', ''),
                                severity=self._convert_severity(message.get('severity', 1)),
                                rule_id=message.get('ruleId', 'unknown'),
                                category=self._get_category(message.get('ruleId', '')),
                                suggestion=message.get('fix', {}).get('text', '')
                            )
                            results.append(scan_result)
                
                except json.JSONDecodeError as e:
                    logger.error(f"ESLint输出解析失败: {e}")
            
        except subprocess.TimeoutExpired:
            logger.error(f"ESLint扫描超时: {file_path}")
        except Exception as e:
            logger.error(f"ESLint扫描失败 {file_path}: {e}")
        
        return results
    
    def _convert_severity(self, eslint_severity: int) -> str:
        """转换ESLint严重级别"""
        severity_map = {
            0: "low",      # off
            1: "medium",   # warn  
            2: "high"      # error
        }
        return severity_map.get(eslint_severity, "medium")
    
    def _get_category(self, rule_id: str) -> str:
        """根据规则ID获取类别"""
        rule_categories = {
            'no-unused-vars': 'code_quality',
            'no-undef': 'code_quality',
            'semi': 'style',
            'quotes': 'style',
            'indent': 'style',
            'no-console': 'best_practices',
            'no-debugger': 'best_practices',
            'security': 'security'
        }
        
        # 检查规则ID包含的关键词
        rule_lower = rule_id.lower()
        if 'security' in rule_lower:
            return 'security'
        elif any(keyword in rule_lower for keyword in ['style', 'format', 'indent']):
            return 'style'
        elif any(keyword in rule_lower for keyword in ['unused', 'undef']):
            return 'code_quality'
        else:
            return 'best_practices'
    
    def scan_directory(self, directory_path: str) -> List[ScanResult]:
        """扫描目录"""
        results = []
        
        if not self.is_available():
            logger.warning("ESLint不可用，跳过目录扫描")
            return results
        
        try:
            cmd = [self.executable, '--format', 'json', directory_path]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                eslint_output = json.loads(result.stdout)
                
                for file_result in eslint_output:
                    for message in file_result.get('messages', []):
                        scan_result = ScanResult(
                            tool_name=self.tool_name,
                            file_path=file_result.get('filePath', ''),
                            line_number=message.get('line', 1),
                            message=message.get('message', ''),
                            severity=self._convert_severity(message.get('severity', 1)),
                            rule_id=message.get('ruleId', 'unknown'),
                            category=self._get_category(message.get('ruleId', ''))
                        )
                        results.append(scan_result)
        
        except Exception as e:
            logger.error(f"ESLint目录扫描失败: {e}")
        
        return results
    
    def get_tool_name(self) -> str:
        return self.tool_name
    
    def is_available(self) -> bool:
        """检查ESLint是否可用"""
        try:
            result = subprocess.run([self.executable, '--version'], 
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except:
            return False


class TraditionalScannerService:
    """传统代码扫描服务"""
    
    def __init__(self):
        self.scanners = []
        self._initialize_scanners()
    
    def _initialize_scanners(self):
        """初始化可用扫描器"""
        # 内置Python AST扫描器
        python_scanner = PythonASTScanner()
        self.scanners.append(python_scanner)
        
        # ESLint扫描器（如果可用）
        eslint_scanner = ESLintScanner()
        if eslint_scanner.is_available():
            self.scanners.append(eslint_scanner)
            logger.info("ESLint扫描器已启用")
        else:
            logger.info("ESLint不可用，将使用内置扫描器")
    
    def scan_code(self, file_path: str, code_content: str = "", 
                  tools: Optional[List[str]] = None) -> List[ScanResult]:
        """扫描代码"""
        all_results = []
        
        # 确定要使用的扫描器
        scanners_to_use = []
        for scanner in self.scanners:
            if tools is None or scanner.get_tool_name() in tools:
                scanners_to_use.append(scanner)
        
        # 并行扫描
        def scan_with_scanner(scanner):
            try:
                return scanner.scan_file(file_path, code_content)
            except Exception as e:
                logger.error(f"扫描器 {scanner.get_tool_name()} 失败: {e}")
                return []
        
        # 使用线程池并行执行
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            future_to_scanner = {
                executor.submit(scan_with_scanner, scanner): scanner 
                for scanner in scanners_to_use
            }
            
            for future in concurrent.futures.as_completed(future_to_scanner):
                scanner = future_to_scanner[future]
                try:
                    results = future.result()
                    all_results.extend(results)
                    logger.info(f"{scanner.get_tool_name()} 扫描完成，发现 {len(results)} 个问题")
                except Exception as e:
                    logger.error(f"{scanner.get_tool_name()} 扫描异常: {e}")
        
        # 按严重程度排序
        severity_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        all_results.sort(key=lambda x: severity_order.get(x.severity, 0), reverse=True)
        
        return all_results
    
    def scan_directory(self, directory_path: str, tools: Optional[List[str]] = None) -> List[ScanResult]:
        """扫描目录"""
        all_results = []
        
        for scanner in self.scanners:
            if tools is None or scanner.get_tool_name() in tools:
                try:
                    results = scanner.scan_directory(directory_path)
                    all_results.extend(results)
                    logger.info(f"{scanner.get_tool_name()} 目录扫描完成，发现 {len(results)} 个问题")
                except Exception as e:
                    logger.error(f"{scanner.get_tool_name()} 目录扫描异常: {e}")
        
        return all_results
    
    def get_available_tools(self) -> List[str]:
        """获取可用的扫描工具列表"""
        return [scanner.get_tool_name() for scanner in self.scanners]
    
    def convert_to_ai_format(self, scan_results: List[ScanResult]) -> Dict[str, Any]:
        """将扫描结果转换为AI Agent可理解的格式"""
        ai_issues = []
        
        for result in scan_results:
            ai_issue = {
                "type": "traditional_scan",
                "tool": result.tool_name,
                "file": result.file_path,
                "line": result.line_number,
                "message": result.message,
                "severity": result.severity,
                "category": result.category,
                "rule_id": result.rule_id,
                "suggestion": result.suggestion,
                "code_snippet": result.code_snippet
            }
            ai_issues.append(ai_issue)
        
        return {
            "tool_name": "TraditionalScannerService",
            "scan_type": "multi_tool",
            "total_issues": len(ai_issues),
            "issues": ai_issues,
            "timestamp": datetime.now().isoformat()
        }