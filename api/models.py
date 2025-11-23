from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class ReviewRequest(BaseModel):
    """审查请求模型"""
    repo_name: str
    pr_number: int
    pr_title: str
    pr_description: str
    diff: str
    files: Optional[List[Dict[str, Any]]] = None

class ReviewFinding(BaseModel):
    """审查发现"""
    type: str
    severity: str
    line: Optional[int] = None
    message: str
    suggestion: Optional[str] = None

class ReviewResponse(BaseModel):
    """审查响应"""
    status: str
    repo_name: str
    pr_number: int
    findings_count: int
    report: str
    findings: List[ReviewFinding]
    duration: Optional[float] = None

class WebhookPayload(BaseModel):
    """Webhook载荷"""
    action: str
    pull_request: Dict[str, Any]
    repository: Dict[str, Any]

class FeedbackRequest(BaseModel):
    """反馈请求"""
    review_id: int
    finding_id: str
    feedback_type: str  # accept, reject, unclear
    comment: Optional[str] = None

class GitHubPRRequest(BaseModel):
    """GitHub PR请求模型"""
    repo_name: str
    pr_number: int

class GitHubPRResponse(BaseModel):
    """GitHub PR响应模型"""
    title: str
    body: str
    diff: str
    files: List[Dict[str, Any]]
    number: int
    state: str
    html_url: str
    user: str
    created_at: str
    updated_at: str
