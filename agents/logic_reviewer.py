import json
from typing import Dict, Any
from services.llm_service import LLMService
from utils.prompt_builder import PromptBuilder
from agents.base_agent import BaseAgent


class LogicReviewerAgent(BaseAgent):
    """逻辑审查员Agent - 负责业务逻辑分析"""

    def __init__(self):
        super().__init__("Logic Reviewer")
        self.llm = LLMService()

    async def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行逻辑审查"""
        try:
            diff = context.get("diff", "")
            pr_title = context.get("pr_title", "")
            pr_description = context.get("pr_description", "")
            file_path = context.get("file_path", "")
            language = context.get("language", "unknown")

            # 如果静态分析发现太多问题，跳过逻辑审查
            previous_findings = context.get("previous_findings", [])
            if len(previous_findings) > 20:
                self.logger.info("Skipping logic review due to too many static issues")
                return {
                    "agent": self.name,
                    "findings": [],
                    "skipped": True,
                }

            # 构建Prompt
            review_context = PromptBuilder.build_review_context(
                diff=diff,
                pr_title=pr_title,
                pr_description=pr_description,
                file_path=file_path,
                language=language,
            )

            prompt = PromptBuilder.build_logic_reviewer_prompt(review_context)

            # 调用LLM
            response = await self.llm.call(prompt)

            # 解析响应
            findings = self._parse_response(response)

            self.logger.info(f"Logic review completed: {len(findings)} issues found")

            return {
                "agent": self.name,
                "findings": findings,
                "raw_response": response,
            }

        except Exception as e:
            self.logger.error(f"Error in logic review: {str(e)}")
            return {
                "agent": self.name,
                "findings": [],
                "error": str(e),
            }

    def _parse_response(self, response: str) -> list:
        """从LLM响应中解析JSON"""
        try:
            # 检查响应是否为空
            if not response or response.strip() == "":
                self.logger.warning("Empty LLM response received")
                return []
                
            # 检查响应是否包含错误信息
            if response.startswith("Error:") or "timeout" in response.lower():
                self.logger.warning(f"LLM returned error response: {response}")
                return []
            
            # 尝试提取JSON - 改进JSON提取逻辑
            self.logger.debug(f"Raw LLM response length: {len(response)}")
            self.logger.debug(f"Raw LLM response (first 200 chars): {response[:200]}")
            
            # 尝试直接解析整个响应
            try:
                data = json.loads(response)
                issues = data.get('issues', [])
                self.logger.info(f"Successfully parsed JSON, found {len(issues)} issues")
                return issues
            except json.JSONDecodeError:
                pass  # 继续尝试其他解析方法
            
            # 尝试从响应中提取JSON对象
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1

            if start_idx != -1 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                self.logger.debug(f"Extracted JSON string length: {len(json_str)}")
                self.logger.debug(f"Extracted JSON string: {json_str}")
                
                data = json.loads(json_str)
                issues = data.get('issues', [])
                
                # 验证返回的数据结构
                valid_issues = []
                for issue in issues:
                    if self._is_valid_issue(issue):
                        valid_issues.append(issue)
                        self.logger.debug(f"Valid issue added: {issue.get('message', 'Unknown')}")
                    else:
                        self.logger.warning(f"Invalid issue structure: {issue}")
                
                self.logger.info(f"Successfully parsed JSON, found {len(valid_issues)} valid issues")
                return valid_issues

            # 如果没有找到JSON，返回模拟问题以保持工作流程运行
            self.logger.warning("No JSON found in LLM response, returning mock issue for debugging")
            return [{
                "type": "llm_response_error",
                "severity": "major",
                "line": -1,
                "message": "LLM响应解析失败",
                "description": f"LLM返回的响应无法解析为JSON。原始响应: {response[:200]}...",
                "impact": "可能导致逻辑审查不完整",
                "suggestion": "请检查LLM服务配置或提示词格式"
            }]
        except json.JSONDecodeError as e:
            self.logger.warning(f"Failed to parse LLM response as JSON: {str(e)}")
            # 返回一个错误信息以便调试
            return [{
                "type": "json_parse_error",
                "severity": "major",
                "line": -1,
                "message": "JSON解析错误",
                "description": f"无法解析LLM响应为JSON格式: {str(e)}",
                "impact": "逻辑审查可能不完整",
                "suggestion": "请检查LLM服务配置和提示词格式"
            }]
        except Exception as e:
            self.logger.error(f"Unexpected error in _parse_response: {str(e)}")
            return [{
                "type": "parsing_error",
                "severity": "major",
                "line": -1,
                "message": "响应解析异常",
                "description": f"解析LLM响应时发生未预期的错误: {str(e)}",
                "impact": "逻辑审查可能不完整",
                "suggestion": "请联系开发团队检查服务配置"
            }]
    
    def _is_valid_issue(self, issue: dict) -> bool:
        """验证issue的结构是否有效"""
        if not isinstance(issue, dict):
            return False
            
        # 检查必需字段
        required_fields = ["type", "severity"]
        for field in required_fields:
            if field not in issue or not issue[field]:
                return False
        
        # 检查是否有有效的描述或消息
        message = issue.get("message", "").strip()
        description = issue.get("description", "").strip()
        
        if not message and not description:
            return False
            
        # 检查是否是占位符数据
        placeholder_text = ["unknown", "未知", "test", "demo", "placeholder"]
        text_to_check = (message + " " + description).lower()
        for placeholder in placeholder_text:
            if placeholder in text_to_check:
                return False
        
        return True

