from typing import Dict, Any, Optional, Tuple
from github import Github
from github.Repository import Repository
from github.PullRequest import PullRequest
import hmac
import hashlib
from config.settings import settings
from utils.logger import logger


class GitHubService:
    """GitHub API交互服务"""

    def __init__(self):
        self.token = settings.GITHUB_TOKEN
        self.webhook_secret = settings.GITHUB_WEBHOOK_SECRET
        
        # 检查 GitHub token 是否设置
        if not self.token or self.token == "your_github_token_here":
            print("GitHub token 未设置，将使用匿名访问")
            self.github = Github()
        else:
            self.github = Github(self.token)
        
        self.logger = logger

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        """验证GitHub Webhook签名"""
        try:
            expected_signature = 'sha256=' + hmac.new(
                self.webhook_secret.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()

            return hmac.compare_digest(signature, expected_signature)

        except Exception as e:
            self.logger.error(f"Webhook verification error: {str(e)}")
            return False

    def parse_webhook_event(self, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """解析GitHub Webhook事件"""
        try:
            action = payload.get("action")

            # 只处理PR打开、同步和重新打开的事件
            if action not in ["opened", "synchronize", "reopened"]:
                return None

            pr = payload.get("pull_request", {})
            repo = payload.get("repository", {})

            return {
                "action": action,
                "repo_name": repo.get("full_name"),
                "pr_number": pr.get("number"),
                "pr_title": pr.get("title"),
                "pr_description": pr.get("body", ""),
                "pr_url": pr.get("html_url"),
                "base_ref": pr.get("base", {}).get("ref"),
                "head_ref": pr.get("head", {}).get("ref"),
            }

        except Exception as e:
            self.logger.error(f"Error parsing webhook: {str(e)}")
            return None

    def get_pr_diff(self, repo_full_name: str, pr_number: int) -> Optional[str]:
        """获取PR的完整Diff"""
        try:
            self.logger.info(f"Getting PR diff for {repo_full_name}#{pr_number}")
            
            # 验证仓库名称格式
            if not repo_full_name or '/' not in repo_full_name:
                raise ValueError(f"Invalid repo format: {repo_full_name}. Expected 'owner/repo'")
            
            repo = self.github.get_repo(repo_full_name)
            self.logger.info(f"Successfully accessed repo: {repo.full_name}")
            
            pr = repo.get_pull(pr_number)
            self.logger.info(f"Successfully accessed PR: {pr.number} - {pr.title}")
            
            # 获取PR的diff文件列表
            files = pr.get_files()
            files_list = list(files)  # 将PaginatedList转换为普通list
            self.logger.info(f"Found {len(files_list)} files in PR")
            
            diff_text = ""
            
            for file in files_list:
                diff_text += f"diff --git a/{file.filename} b/{file.filename}\n"
                diff_text += f"--- a/{file.filename}\n"
                diff_text += f"+++ b/{file.filename}\n"
                
                # 如果文件有patch内容，添加patch
                if file.patch:
                    # 解析patch的行号信息
                    patch_lines = file.patch.split('\n')
                    for line in patch_lines:
                        if line.startswith('@@'):
                            diff_text += f"{line}\n"
                            break
                    diff_text += f"{file.patch}\n\n"
                else:
                    # 如果没有patch内容，添加空行
                    diff_text += "\n"
            
            self.logger.info(f"Generated diff text length: {len(diff_text)}")
            return diff_text
            
        except Exception as e:
            self.logger.error(f"Error getting PR diff: {str(e)}")
            self.logger.error(f"Error type: {type(e).__name__}")
            self.logger.error(f"Error details: {str(e)}")
            raise  # 重新抛出异常，让上层处理

    def get_pr_files(self, repo_full_name: str, pr_number: int) -> list:
        """获取PR中修改的文件列表"""
        try:
            self.logger.info(f"Getting PR files for {repo_full_name}#{pr_number}")
            
            # 验证仓库名称格式
            if not repo_full_name or '/' not in repo_full_name:
                raise ValueError(f"Invalid repo format: {repo_full_name}. Expected 'owner/repo'")
            
            repo = self.github.get_repo(repo_full_name)
            self.logger.info(f"Successfully accessed repo: {repo.full_name}")
            
            pr = repo.get_pull(pr_number)
            self.logger.info(f"Successfully accessed PR: {pr.number} - {pr.title}")
            
            files = []
            for file in pr.get_files():
                files.append({
                    "filename": file.filename,
                    "status": file.status,
                    "additions": file.additions,
                    "deletions": file.deletions,
                    "changes": file.changes,
                    "patch": file.patch
                })
            
            self.logger.info(f"Found {len(files)} files in PR")
            return files
            
        except Exception as e:
            self.logger.error(f"Error getting PR files: {str(e)}")
            self.logger.error(f"Error type: {type(e).__name__}")
            self.logger.error(f"Error details: {str(e)}")
            raise  # 重新抛出异常，让上层处理
    
    def get_pr_info(self, repo_full_name: str, pr_number: int) -> Optional[dict]:
        """获取PR的基本信息"""
        try:
            self.logger.info(f"Getting PR info for {repo_full_name}#{pr_number}")
            
            # 验证仓库名称格式
            if not repo_full_name or '/' not in repo_full_name:
                raise ValueError(f"Invalid repo format: {repo_full_name}. Expected 'owner/repo'")
            
            repo = self.github.get_repo(repo_full_name)
            self.logger.info(f"Successfully accessed repo: {repo.full_name}")
            
            pr = repo.get_pull(pr_number)
            self.logger.info(f"Successfully accessed PR: {pr.number} - {pr.title}")
            
            return {
                "title": pr.title,
                "body": pr.body or "",
                "number": pr.number,
                "state": pr.state,
                "html_url": pr.html_url,
                "user": pr.user.login,
                "created_at": pr.created_at.isoformat(),
                "updated_at": pr.updated_at.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting PR info: {str(e)}")
            self.logger.error(f"Error type: {type(e).__name__}")
            self.logger.error(f"Error details: {str(e)}")
            raise  # 重新抛出异常，让上层处理

    def post_review_comment(
            self,
            repo_full_name: str,
            pr_number: int,
            body: str,
            commit_id: Optional[str] = None,
            path: Optional[str] = None,
            position: Optional[int] = None,
    ) -> bool:
        """发表审查评论"""
        # 显示GitHub集成功能即将推出的提示
        self.logger.warning("GitHub集成功能即将推出！")
        return False

    def post_review(
            self,
            repo_full_name: str,
            pr_number: int,
            body: str,
            event: str = "COMMENT"
    ) -> bool:
        """发表完整的PR审查评论"""
        # 显示GitHub集成功能即将推出的提示
        self.logger.warning("GitHub集成功能即将推出！")
        return False

    def add_pr_label(self, repo_full_name: str, pr_number: int, labels: list) -> bool:
        """为PR添加标签"""
        # 显示GitHub集成功能即将推出的提示
        self.logger.warning("GitHub集成功能即将推出！")
        return False
