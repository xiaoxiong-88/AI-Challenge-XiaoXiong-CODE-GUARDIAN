"""
代码解析工具 - 用于解析diff和代码结构
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from utils.logger import logger


class DiffParser:
    """Diff解析器"""

    @staticmethod
    def parse_unified_diff(diff_text: str) -> List[Dict[str, Any]]:
        """
        解析统一格式的diff

        Returns:
            包含文件变更信息的列表
        """
        changes = []
        current_file = None
        current_hunks = []

        lines = diff_text.split('\n')
        i = 0

        while i < len(lines):
            line = lines[i]

            # 文件头
            if line.startswith('diff --git'):
                if current_file:
                    changes.append({
                        "file": current_file,
                        "hunks": current_hunks
                    })

                parts = line.split()
                if len(parts) >= 4:
                    current_file = parts[3].lstrip('b/')
                    current_hunks = []

            # Hunk头
            elif line.startswith('@@'):
                hunk_header = line
                hunk_lines = []
                i += 1

                # 收集hunk的行
                while i < len(lines) and not lines[i].startswith('@@') and not lines[i].startswith('diff'):
                    hunk_lines.append(lines[i])
                    i += 1

                current_hunks.append({
                    "header": hunk_header,
                    "lines": hunk_lines
                })

                continue

            i += 1

        # 添加最后一个文件
        if current_file:
            changes.append({
                "file": current_file,
                "hunks": current_hunks
            })

        return changes

    @staticmethod
    def extract_added_lines(diff_text: str) -> List[Tuple[str, int, str]]:
        """
        提取所有添加的行

        Returns:
            (文件名, 行号, 代码) 的列表
        """
        added_lines = []
        current_file = None
        line_number = 0

        for line in diff_text.split('\n'):
            # 文件变更
            if line.startswith('diff --git'):
                parts = line.split()
                if len(parts) >= 4:
                    current_file = parts[3].lstrip('b/')
                line_number = 0

            # Hunk头，更新行号
            elif line.startswith('@@'):
                match = re.search(r'\+(\d+)', line)
                if match:
                    line_number = int(match.group(1))

            # 添加的行
            elif line.startswith('+') and not line.startswith('+++'):
                added_lines.append((current_file, line_number, line[1:]))
                line_number += 1

            # 未变更的行
            elif line.startswith(' '):
                line_number += 1

        return added_lines

    @staticmethod
    def extract_removed_lines(diff_text: str) -> List[Tuple[str, int, str]]:
        """
        提取所有删除的行

        Returns:
            (文件名, 行号, 代码) 的列表
        """
        removed_lines = []
        current_file = None
        line_number = 0

        for line in diff_text.split('\n'):
            # 文件变更
            if line.startswith('diff --git'):
                parts = line.split()
                if len(parts) >= 4:
                    current_file = parts[3].lstrip('b/')
                line_number = 0

            # Hunk头，更新行号
            elif line.startswith('@@'):
                match = re.search(r'-(\d+)', line)
                if match:
                    line_number = int(match.group(1))

            # 删除的行
            elif line.startswith('-') and not line.startswith('---'):
                removed_lines.append((current_file, line_number, line[1:]))
                line_number += 1

            # 未变更的行
            elif line.startswith(' '):
                line_number += 1

        return removed_lines

    @staticmethod
    def get_file_stats(diff_text: str) -> Dict[str, Any]:
        """
        获取diff的统计信息
        """
        stats = {
            "total_additions": 0,
            "total_deletions": 0,
            "files_changed": 0,
            "files": []
        }

        current_file = None
        file_stats = {}

        for line in diff_text.split('\n'):
            # 文件变更
            if line.startswith('diff --git'):
                parts = line.split()
                if len(parts) >= 4:
                    current_file = parts[3].lstrip('b/')
                    if current_file not in file_stats:
                        file_stats[current_file] = {
                            "additions": 0,
                            "deletions": 0
                        }

            # 添加的行
            elif line.startswith('+') and not line.startswith('+++'):
                file_stats[current_file]["additions"] += 1
                stats["total_additions"] += 1

            # 删除的行
            elif line.startswith('-') and not line.startswith('---'):
                file_stats[current_file]["deletions"] += 1
                stats["total_deletions"] += 1

        stats["files_changed"] = len(file_stats)
        stats["files"] = file_stats

        return stats


class CodeAnalyzer:
    """代码分析工具"""

    @staticmethod
    def detect_language(filename: str) -> str:
        """检测编程语言"""
        extension_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".java": "java",
            ".go": "go",
            ".rs": "rust",
            ".cpp": "cpp",
            ".cc": "cpp",
            ".cxx": "cpp",
            ".c": "c",
            ".h": "c",
            ".hpp": "cpp",
            ".hxx": "cpp",
            ".cs": "csharp",
            ".rb": "ruby",
            ".php": "php",
            ".sql": "sql",
            ".json": "json",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".xml": "xml",
            ".html": "html",
            ".htm": "html",
            ".css": "css",
            ".scss": "scss",
            ".less": "less",
            ".sh": "shell",
            ".bash": "shell",
        }

        for ext, lang in extension_map.items():
            if filename.endswith(ext):
                return lang

        return "unknown"

    @staticmethod
    def count_lines(code: str) -> Dict[str, int]:
        """
        统计代码行数
        """
        lines = code.split('\n')
        
        # 移除末尾的空行
        while lines and lines[-1].strip() == '':
            lines.pop()
        
        total = len(lines)
        blank = sum(1 for line in lines if line.strip() == '')
        comments = sum(1 for line in lines if line.strip().startswith('#') or line.strip().startswith('//'))
        code_lines = total - blank - comments

        return {
            "total": total,
            "code": code_lines,
            "blank": blank,
            "comments": comments
        }

    @staticmethod
    def find_imports(code: str, language: str = "python") -> List[str]:
        """
        提取代码中的导入语句
        """
        imports = []

        if language == "python":
            # Python import patterns
            patterns = [
                r'^import\s+(.+)$',
                r'^from\s+(.+?)\s+import',
            ]
        elif language in ["javascript", "typescript"]:
            # JS/TS import patterns
            patterns = [
                r"^import\s+.*?from\s+['\"](.+?)['\"]",
                r'^require\(["\'](.+?)["\']\)',
            ]
        elif language == "java":
            # Java import patterns
            patterns = [
                r'^import\s+(.+);$',
            ]
        else:
            return imports

        for line in code.split('\n'):
            for pattern in patterns:
                match = re.search(pattern, line)
                if match:
                    imports.append(match.group(1))

        return list(set(imports))  # 去重

    @staticmethod
    def find_functions(code: str, language: str = "python") -> List[Dict[str, Any]]:
        """
        提取代码中的函数定义
        """
        functions = []

        if language == "python":
            pattern = r'^def\s+(\w+)\s*\((.*?)\):'
            for i, line in enumerate(code.split('\n'), 1):
                match = re.search(pattern, line)
                if match:
                    functions.append({
                        "name": match.group(1),
                        "params": match.group(2),
                        "line": i
                    })

        elif language == "javascript" or language == "typescript":
            patterns = [
                (r'function\s+(\w+)\s*\((.*?)\)', 'function'),
                (r'const\s+(\w+)\s*=\s*\((.*?)\)\s*=>', 'arrow'),
                (r'(\w+)\s*\((.*?)\)\s*{', 'method'),
            ]
            for i, line in enumerate(code.split('\n'), 1):
                for pattern, func_type in patterns:
                    match = re.search(pattern, line)
                    if match:
                        functions.append({
                            "name": match.group(1),
                            "params": match.group(2) if len(match.groups()) > 1 else "",
                            "type": func_type,
                            "line": i
                        })

        elif language == "java":
            pattern = r'(?:public|private|protected)?\s*(?:static)?\s*\w+\s+(\w+)\s*\((.*?)\)'
            for i, line in enumerate(code.split('\n'), 1):
                match = re.search(pattern, line)
                if match:
                    functions.append({
                        "name": match.group(1),
                        "params": match.group(2),
                        "line": i
                    })

        return functions

    @staticmethod
    def find_variables(code: str, language: str = "python") -> List[Dict[str, Any]]:
        """
        提取代码中的变量定义
        """
        variables = []

        if language == "python":
            pattern = r'^\s*(\w+)\s*=\s*(.+?)$'
            for i, line in enumerate(code.split('\n'), 1):
                match = re.search(pattern, line)
                if match:
                    variables.append({
                        "name": match.group(1),
                        "value": match.group(2),
                        "line": i
                    })

        elif language == "javascript" or language == "typescript":
            patterns = [
                r'(?:var|let|const)\s+(\w+)\s*=\s*(.+?)(?:;|$)',
            ]
            for i, line in enumerate(code.split('\n'), 1):
                for pattern in patterns:
                    match = re.search(pattern, line)
                    if match:
                        variables.append({
                            "name": match.group(1),
                            "value": match.group(2),
                            "line": i
                        })

        return variables

    @staticmethod
    def find_security_keywords(code: str) -> List[Dict[str, Any]]:
        """
        查找代码中的安全敏感关键字
        """
        security_keywords = [
            {"keyword": "password", "severity": "high", "category": "secrets"},
            {"keyword": "secret", "severity": "high", "category": "secrets"},
            {"keyword": "token", "severity": "high", "category": "secrets"},
            {"keyword": "api_key", "severity": "high", "category": "secrets"},
            {"keyword": "private_key", "severity": "critical", "category": "secrets"},
            {"keyword": "sql", "severity": "high", "category": "injection"},
            {"keyword": "injection", "severity": "high", "category": "injection"},
            {"keyword": "xss", "severity": "high", "category": "xss"},
            {"keyword": "csrf", "severity": "high", "category": "csrf"},
            {"keyword": "eval", "severity": "critical", "category": "code_execution"},
            {"keyword": "exec", "severity": "critical", "category": "code_execution"},
            {"keyword": "subprocess", "severity": "high", "category": "code_execution"},
            {"keyword": "os.system", "severity": "high", "category": "code_execution"},
            {"keyword": "pickle", "severity": "high", "category": "deserialization"},
            {"keyword": "deserialize", "severity": "high", "category": "deserialization"},
        ]

        findings = []
        code_lower = code.lower()

        for i, line in enumerate(code.split('\n'), 1):
            line_lower = line.lower()
            for kw_info in security_keywords:
                if kw_info["keyword"] in line_lower:
                    findings.append({
                        "line": i,
                        "keyword": kw_info["keyword"],
                        "severity": kw_info["severity"],
                        "category": kw_info["category"],
                        "context": line.strip()[:100]
                    })

        return findings

    @staticmethod
    def calculate_complexity(code: str, language: str = "python") -> Dict[str, Any]:
        """
        计算代码复杂度
        """
        lines = code.split('\n')

        # 基础指标
        total_lines = len(lines)
        blank_lines = sum(1 for line in lines if line.strip() == '')
        comment_lines = sum(1 for line in lines if line.strip().startswith('#'))

        # 循环和条件复杂度
        loop_keywords = ['for', 'while', 'do', 'foreach']
        condition_keywords = ['if', 'else', 'switch', 'case', 'catch']

        loop_count = sum(
            code_lower.count(kw)
            for kw in loop_keywords
            for code_lower in [code.lower()]
        )

        condition_count = sum(
            code_lower.count(kw)
            for kw in condition_keywords
            for code_lower in [code.lower()]
        )

        # 循环复杂度 (Cyclomatic Complexity)
        # CC = 条件分支数 + 1
        cyclomatic_complexity = condition_count + loop_count + 1

        return {
            "total_lines": total_lines,
            "blank_lines": blank_lines,
            "comment_lines": comment_lines,
            "code_lines": total_lines - blank_lines - comment_lines,
            "loops": loop_count,
            "conditions": condition_count,
            "cyclomatic_complexity": cyclomatic_complexity,
            "complexity_level": "high" if cyclomatic_complexity > 10 else "medium" if cyclomatic_complexity > 5 else "low"
        }

