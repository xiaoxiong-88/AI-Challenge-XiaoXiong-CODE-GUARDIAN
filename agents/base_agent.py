from abc import ABC, abstractmethod
from typing import Dict, Any, List
from utils.logger import logger


class BaseAgent(ABC):
    """所有Agent的基类"""

    def __init__(self, name: str):
        self.name = name
        self.logger = logger

    @abstractmethod
    async def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行分析"""
        pass

    def format_findings(self, findings: List[Dict[str, Any]]) -> str:
        """格式化发现结果"""
        if not findings:
            return "✅ No issues found"

        output = f"\n### {self.name} Report\n"
        for i, finding in enumerate(findings, 1):
            output += f"\n**Issue {i}**: {finding.get('message', 'Unknown issue')}\n"
            output += f"- **Severity**: {finding.get('severity', 'unknown')}\n"
            if 'line' in finding:
                output += f"- **Line**: {finding['line']}\n"
            if 'suggestion' in finding:
                output += f"- **Suggestion**: {finding['suggestion']}\n"

        return output
