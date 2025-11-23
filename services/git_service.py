from typing import Optional
import git
from pathlib import Path
from config.settings import settings
from utils.logger import logger


class GitService:
    """本地Git操作服务"""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.logger = logger

        try:
            self.repo = git.Repo(self.repo_path)
        except Exception as e:
            self.logger.error(f"Error initializing git repo: {str(e)}")
            self.repo = None

    def get_file_language(self, filename: str) -> str:
        """根据文件扩展名判断编程语言"""
        extension_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".java": "java",
            ".go": "go",
            ".rs": "rust",
            ".cpp": "cpp",
            ".c": "c",
            ".h": "c",
            ".hpp": "cpp",
            ".cs": "csharp",
            ".rb": "ruby",
            ".php": "php",
            ".sql": "sql",
            ".json": "json",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".xml": "xml",
            ".html": "html",
            ".css": "css",
            ".scss": "scss",
        }

        for ext, lang in extension_map.items():
            if filename.endswith(ext):
                return lang

        return "unknown"

    def extract_diff_chunks(self, diff_text: str) -> list:
        """将diff分解为逻辑块"""
        chunks = []
        current_chunk = []
        current_file = None

        for line in diff_text.split('\n'):
            if line.startswith('diff --git'):
                if current_chunk:
                    chunks.append({
                        "file": current_file,
                        "diff": '\n'.join(current_chunk)
                    })
                current_chunk = []
                # 提取文件名
                parts = line.split()
                if len(parts) >= 4:
                    current_file = parts[3].lstrip('b/')

            current_chunk.append(line)

        if current_chunk:
            chunks.append({
                "file": current_file,
                "diff": '\n'.join(current_chunk)
            })

        return chunks
