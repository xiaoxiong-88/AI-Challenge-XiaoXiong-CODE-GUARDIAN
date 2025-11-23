from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
import hmac
import hashlib
import json
from typing import Optional
from api.models import ReviewRequest, ReviewResponse, WebhookPayload, FeedbackRequest, GitHubPRRequest, GitHubPRResponse
from services.github_service import GitHubService
from workflow.state import ReviewState
from workflow.graph_builder import ReviewGraphBuilder
from storage.database import ReviewRecord, Feedback, SessionLocal, get_db
from utils.logger import logger
from config.settings import settings
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

router = APIRouter()

github_service = GitHubService()
graph_builder = ReviewGraphBuilder()


@router.post("/webhook/github")
async def github_webhook(request: Request):
    """处理GitHub Webhook"""
    try:
        # 验证签名
        signature = request.headers.get("X-Hub-Signature-256", "")
        payload_bytes = await request.body()

        if not github_service.verify_webhook(payload_bytes, signature):
            logger.warning("Invalid webhook signature")
            return JSONResponse({"error": "Invalid signature"}, status_code=401)

        # 解析payload
        payload = json.loads(payload_bytes)
        pr_info = github_service.parse_webhook_event(payload)

        if not pr_info:
            return JSONResponse({"status": "skipped"}, status_code=200)

        # 异步处理审查任务
        asyncio.create_task(process_pr_review(pr_info))

        return JSONResponse({"status": "processing"}, status_code=202)

    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return JSONResponse({"error": str(e)}, status_code=500)


async def process_pr_review(pr_info: dict):
    """异步处理PR审查"""
    try:
        repo_name = pr_info["repo_name"]
        pr_number = pr_info["pr_number"]

        logger.info(f"Processing PR review: {repo_name}#{pr_number}")
        logger.warning("GitHub集成功能即将推出！")

        # 获取PR的diff和文件信息（现在会返回None）
        diff = github_service.get_pr_diff(repo_name, pr_number)
        files = github_service.get_pr_files(repo_name, pr_number)

        if not diff:
            logger.warning("GitHub集成功能即将推出！无法获取PR diff。")
            return

        # 创建审查状态
        review_state = ReviewState(
            repo_name=repo_name,
            pr_number=pr_number,
            pr_title=pr_info.get("pr_title", ""),
            pr_description=pr_info.get("pr_description", ""),
            diff=diff,
            files=files,
        )

        # 运行审查流程
        result_state = graph_builder.run_review(review_state)

        # 保存审查记录
        db = SessionLocal()
        try:
            review_record = ReviewRecord(
                repo_name=repo_name,
                pr_number=pr_number,
                pr_title=pr_info.get("pr_title", ""),
                pr_url=pr_info.get("pr_url", ""),
                diff_hash="",
                findings_count=len(result_state.synthesis_result.get("findings", [])) if result_state.synthesis_result else 0,
                report=result_state.final_report,
                review_data=result_state.to_dict(),
            )
            db.add(review_record)
            db.commit()
            logger.info(f"Saved review record for PR #{pr_number}")
        finally:
            db.close()

        # 发表审查意见到PR
        success = github_service.post_review(
            repo_name,
            pr_number,
            result_state.final_report or "未发现问题"
        )

        if success:
            logger.info(f"Posted review comment to PR #{pr_number}")
        else:
            logger.warning("GitHub集成功能即将推出！无法发表审查评论到PR。")

    except Exception as e:
        logger.error(f"Error processing PR review: {str(e)}")


@router.post("/review", response_model=ReviewResponse)
def manual_review(request: ReviewRequest, db: Session = Depends(get_db)):
    """手动触发审查"""
    try:
        logger.info(f"Manual review requested for {request.repo_name}#{request.pr_number}")

        # 创建审查状态
        review_state = ReviewState(
            repo_name=request.repo_name,
            pr_number=request.pr_number,
            pr_title=request.pr_title,
            pr_description=request.pr_description,
            diff=request.diff,
            files=request.files or [],
        )

        # 运行审查流程
        result_state = graph_builder.run_review(review_state)

        # 保存审查记录
        review_record = ReviewRecord(
            repo_name=request.repo_name,
            pr_number=request.pr_number,
            pr_title=request.pr_title,
            findings_count=len(result_state.synthesis_result.get("findings", [])) if result_state.synthesis_result else 0,
            report=result_state.final_report,
            review_data=result_state.to_dict(),
        )
        db.add(review_record)
        db.commit()

        return ReviewResponse(
            status="completed",
            repo_name=request.repo_name,
            pr_number=request.pr_number,
            findings_count=len(result_state.synthesis_result.get("findings", [])) if result_state.synthesis_result else 0,
            report=result_state.final_report,
            findings=[],
            duration=(result_state.end_time or 0) - (result_state.start_time or 0)
            if result_state.end_time else None,
        )

    except Exception as e:
        logger.error(f"Error in manual review: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/review/{review_id}")
def get_review(review_id: int, db: Session = Depends(get_db)):
    """获取审查历史"""
    try:
        review = db.query(ReviewRecord).filter(ReviewRecord.id == review_id).first()

        if not review:
            raise HTTPException(status_code=404, detail="Review not found")

        return {
            "id": review.id,
            "repo_name": review.repo_name,
            "pr_number": review.pr_number,
            "findings_count": review.findings_count,
            "report": review.report,
            "created_at": review.created_at,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting review: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/feedback")
def submit_feedback(request: FeedbackRequest, db: Session = Depends(get_db)):
    """提交反馈"""
    try:
        from storage.database import Feedback

        feedback = Feedback(
            review_id=request.review_id,
            finding_id=request.finding_id,
            feedback_type=request.feedback_type,
            comment=request.comment,
        )
        db.add(feedback)
        db.commit()

        logger.info(f"Feedback recorded: {request.feedback_type}")

        return {"status": "success", "feedback_id": feedback.id}

    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/github/pr", response_model=GitHubPRResponse)
async def get_github_pr(request: GitHubPRRequest):
    """从GitHub获取PR信息"""
    try:
        logger.info(f"Getting GitHub PR: {request.repo_name}#{request.pr_number}")
        
        # 验证输入参数
        if not request.repo_name or not request.pr_number:
            raise HTTPException(status_code=400, detail="Repository name and PR number are required")
        
        # 检查仓库名称格式
        if '/' not in request.repo_name:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid repository format: {request.repo_name}. Expected 'owner/repo'"
            )
        
        # 检查GitHub token设置
        if not settings.GITHUB_TOKEN or settings.GITHUB_TOKEN == "your_github_token_here":
            logger.warning("No GitHub token configured, using anonymous access")
        
        # 获取PR基本信息
        logger.info("Fetching PR info...")
        try:
            pr_info = github_service.get_pr_info(request.repo_name, request.pr_number)
        except Exception as e:
            logger.error(f"Failed to get PR info: {str(e)}")
            if "404" in str(e) or "Not Found" in str(e):
                raise HTTPException(
                    status_code=404,
                    detail=f"PR not found: {request.repo_name}#{request.pr_number}. Please check the repository name and PR number."
                )
            elif "403" in str(e) or "Forbidden" in str(e):
                raise HTTPException(
                    status_code=403,
                    detail=f"Access denied to repository {request.repo_name}. Please check your GitHub token permissions."
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error fetching PR info: {str(e)}"
                )
        
        if not pr_info:
            logger.error(f"PR not found: {request.repo_name}#{request.pr_number}")
            raise HTTPException(
                status_code=404,
                detail=f"PR not found: {request.repo_name}#{request.pr_number}. Please check the repository name and PR number."
            )
        
        logger.info("PR info fetched successfully")
        
        # 获取PR diff
        logger.info("Fetching PR diff...")
        try:
            diff = github_service.get_pr_diff(request.repo_name, request.pr_number)
        except Exception as e:
            logger.error(f"Failed to get PR diff: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching PR diff: {str(e)}"
            )
        
        if not diff:
            logger.error(f"PR diff not found: {request.repo_name}#{request.pr_number}")
            raise HTTPException(
                status_code=404,
                detail=f"PR diff not found: {request.repo_name}#{request.pr_number}"
            )
        
        logger.info(f"PR diff fetched successfully, length: {len(diff)}")
        
        # 获取PR文件列表
        logger.info("Fetching PR files...")
        try:
            files = github_service.get_pr_files(request.repo_name, request.pr_number)
        except Exception as e:
            logger.error(f"Failed to get PR files: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching PR files: {str(e)}"
            )
        
        logger.info(f"PR files fetched successfully, count: {len(files)}")
        
        return GitHubPRResponse(
            title=pr_info["title"],
            body=pr_info["body"],
            diff=diff,
            files=files,
            number=pr_info["number"],
            state=pr_info["state"],
            html_url=pr_info["html_url"],
            user=pr_info["user"],
            created_at=pr_info["created_at"],
            updated_at=pr_info["updated_at"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting GitHub PR: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@router.get("/reviews")
def get_reviews(
    repo_name: Optional[str] = None,
    pr_number: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """获取审查历史列表"""
    try:
        logger.info(f"Getting reviews history - repo: {repo_name}, pr: {pr_number}")
        
        # 构建查询
        query = db.query(ReviewRecord)
        
        # 添加过滤条件
        if repo_name:
            query = query.filter(ReviewRecord.repo_name == repo_name)
        
        if pr_number:
            query = query.filter(ReviewRecord.pr_number == pr_number)
        
        # 按时间倒序排序
        query = query.order_by(ReviewRecord.created_at.desc())
        
        # 分页
        total = query.count()
        reviews = query.offset(offset).limit(limit).all()
        
        # 转换为响应格式
        review_list = []
        for review in reviews:
            review_list.append({
                "id": review.id,
                "repo_name": review.repo_name,
                "pr_number": review.pr_number,
                "pr_title": review.pr_title,
                "pr_url": review.pr_url,
                "findings_count": review.findings_count,
                "created_at": review.created_at,
                "updated_at": review.updated_at,
                "report_summary": review.report[:200] + "..." if len(review.report or "") > 200 else review.report
            })
        
        return {
            "reviews": review_list,
            "total": total,
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        logger.error(f"Error getting reviews history: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reviews/stats")
def get_review_stats(db: Session = Depends(get_db)):
    """获取审查统计信息"""
    try:
        logger.info("Getting review statistics")
        
        # 总审查次数
        total_reviews = db.query(ReviewRecord).count()
        
        # 平均发现问题数
        if total_reviews > 0:
            avg_findings = db.query(ReviewRecord).all()
            avg_findings = sum(r.findings_count for r in avg_findings) / total_reviews
        else:
            avg_findings = 0
        
        # 按仓库统计
        repo_stats = db.query(
            ReviewRecord.repo_name,
            func.count(ReviewRecord.id).label('review_count'),
            func.avg(ReviewRecord.findings_count).label('avg_findings')
        ).group_by(ReviewRecord.repo_name).all()
        
        # 按月统计
        monthly_stats = db.query(
            func.strftime('%Y-%m', ReviewRecord.created_at).label('month'),
            func.count(ReviewRecord.id).label('review_count'),
            func.avg(ReviewRecord.findings_count).label('avg_findings')
        ).group_by(func.strftime('%Y-%m', ReviewRecord.created_at))\
        .order_by(func.strftime('%Y-%m', ReviewRecord.created_at).desc()).all()
        
        return {
            "total_reviews": total_reviews,
            "avg_findings": round(avg_findings, 2),
            "repo_stats": [
                {
                    "repo_name": stat.repo_name,
                    "review_count": stat.review_count,
                    "avg_findings": round(stat.avg_findings, 2)
                }
                for stat in repo_stats
            ],
            "monthly_stats": [
                {
                    "month": stat.month,
                    "review_count": stat.review_count,
                    "avg_findings": round(stat.avg_findings, 2)
                }
                for stat in monthly_stats
            ]
        }
        
    except Exception as e:
        logger.error(f"Error getting review statistics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/reviews/{review_id}")
def delete_review(review_id: int, db: Session = Depends(get_db)):
    """删除审查记录"""
    try:
        logger.info(f"Deleting review record: {review_id}")
        
        review = db.query(ReviewRecord).filter(ReviewRecord.id == review_id).first()
        
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        # 删除相关的反馈记录
        db.query(Feedback).filter(Feedback.review_id == review_id).delete()
        
        # 删除审查记录
        db.delete(review)
        db.commit()
        
        logger.info(f"Review record deleted: {review_id}")
        
        return {"status": "success", "message": "Review deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting review: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}
