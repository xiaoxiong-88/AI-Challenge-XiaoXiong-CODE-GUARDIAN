from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


@dataclass
class ReviewState:
    """审查工作流的状态"""

    # 输入信息
    repo_name: str
    pr_number: int
    pr_title: str
    pr_description: str
    diff: str
    files: List[Dict[str, Any]] = field(default_factory=list)

    # 中间状态
    file_chunks: List[Dict[str, Any]] = field(default_factory=list)

    # 各Agent的结果
    static_analysis_result: Optional[Dict[str, Any]] = None
    logic_review_result: Optional[Dict[str, Any]] = None
    security_analysis_result: Optional[Dict[str, Any]] = None

    # 最终结果
    synthesis_result: Optional[Dict[str, Any]] = None
    final_report: str = ""

    # 元数据
    start_time: Optional[float] = None
    end_time: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "repo_name": self.repo_name,
            "pr_number": self.pr_number,
            "pr_title": self.pr_title,
            "diff_length": len(self.diff),
            "files_count": len(self.files),
            "static_analysis": self.static_analysis_result,
            "logic_review": self.logic_review_result,
            "security_analysis": self.security_analysis_result,
            "final_report": self.final_report,
        }
