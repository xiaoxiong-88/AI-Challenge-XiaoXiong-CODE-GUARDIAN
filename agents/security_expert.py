import json
from typing import Dict, Any
from services.llm_service import LLMService
from utils.prompt_builder import PromptBuilder
from agents.base_agent import BaseAgent


class SecurityExpertAgent(BaseAgent):
    """安全专家Agent - 负责安全漏洞扫描"""

    def __init__(self):
        super().__init__("Security Expert")
        self.llm = LLMService()
        self.critical_keywords = [
            "password", "secret", "token", "api_key", "private_key",
            "sql", "injection", "xss", "csrf", "eval", "exec",
            "subprocess", "os.system", "pickle", "deserialize"
        ]

    async def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行安全分析"""
        try:
            diff = context.get("diff", "")
            pr_title = context.get("pr_title", "")
            pr_description = context.get("pr_description", "")
            file_path = context.get("file_path", "")
            language = context.get("language", "unknown")

            # 构建Prompt
            review_context = PromptBuilder.build_review_context(
                diff=diff,
                pr_title=pr_title,
                pr_description=pr_description,
                file_path=file_path,
                language=language,
            )

            prompt = PromptBuilder.build_security_expert_prompt(review_context)

            # 调用LLM
            response = await self.llm.call(prompt)

            # 解析响应
            findings = self._parse_response(response)

            # 二次扫描：关键字匹配
            keyword_findings = self._keyword_scan(diff)
            findings.extend(keyword_findings)

            self.logger.info(f"Security analysis completed: {len(findings)} vulnerabilities found")

            return {
                "agent": self.name,
                "findings": findings,
                "raw_response": response,
            }

        except Exception as e:
            self.logger.error(f"Error in security analysis: {str(e)}")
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
                vulnerabilities = data.get('vulnerabilities', [])
                self.logger.info(f"Successfully parsed JSON, found {len(vulnerabilities)} vulnerabilities")
                return vulnerabilities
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
                vulnerabilities = data.get('vulnerabilities', [])
                
                # 验证返回的数据结构
                valid_vulnerabilities = []
                for vuln in vulnerabilities:
                    if self._is_valid_vulnerability(vuln):
                        valid_vulnerabilities.append(vuln)
                        self.logger.debug(f"Valid vulnerability added: {vuln.get('message', 'Unknown')}")
                    else:
                        self.logger.warning(f"Invalid vulnerability structure: {vuln}")
                
                self.logger.info(f"Successfully parsed JSON, found {len(valid_vulnerabilities)} valid vulnerabilities")
                return valid_vulnerabilities

            # 如果没有找到JSON，返回模拟漏洞以保持工作流程运行
            self.logger.warning("No JSON found in LLM response, returning mock vulnerability for debugging")
            return [{
                "type": "llm_response_error",
                "severity": "medium",
                "line": -1,
                "message": "LLM响应解析失败",
                "description": f"LLM返回的响应无法解析为JSON。原始响应: {response[:200]}...",
                "owasp_category": "A00:2021-Injection",
                "remediation": "请检查LLM服务配置或提示词格式"
            }]
        except json.JSONDecodeError as e:
            self.logger.warning(f"Failed to parse LLM response as JSON: {str(e)}")
            # 返回一个错误信息以便调试
            return [{
                "type": "json_parse_error",
                "severity": "high",
                "line": -1,
                "message": "JSON解析错误",
                "description": f"无法解析LLM响应为JSON格式: {str(e)}",
                "owasp_category": "A00:2021-Injection",
                "remediation": "请检查LLM服务配置和提示词格式"
            }]
        except Exception as e:
            self.logger.error(f"Unexpected error in _parse_response: {str(e)}")
            return [{
                "type": "parsing_error",
                "severity": "high",
                "line": -1,
                "message": "响应解析异常",
                "description": f"解析LLM响应时发生未预期的错误: {str(e)}",
                "owasp_category": "A00:2021-Injection",
                "remediation": "请联系开发团队检查服务配置"
            }]
    
    def _is_valid_vulnerability(self, vulnerability: dict) -> bool:
        """验证vulnerability的结构是否有效"""
        if not isinstance(vulnerability, dict):
            return False
            
        # 检查必需字段
        required_fields = ["type", "severity"]
        for field in required_fields:
            if field not in vulnerability or not vulnerability[field]:
                return False
        
        # 检查是否有有效的描述或消息
        message = vulnerability.get("message", "").strip()
        description = vulnerability.get("description", "").strip()
        
        if not message and not description:
            return False
            
        # 检查是否是占位符数据
        placeholder_text = ["unknown", "未知", "test", "demo", "placeholder"]
        text_to_check = (message + " " + description).lower()
        for placeholder in placeholder_text:
            if placeholder in text_to_check:
                return False
        
        return True

    def _keyword_scan(self, diff: str) -> list:
        """关键字扫描 - 快速发现潜在的敏感操作"""
        findings = []
        lines = diff.split('\n')

        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()

            # 检查敏感关键字
            for keyword in self.critical_keywords:
                if keyword in line_lower and line.startswith('+'):
                    findings.append({
                        "type": "suspicious_keyword",
                        "severity": "medium",
                        "line": line_num,
                        "description": f"Suspicious keyword detected: '{keyword}'",
                        "remediation": "Please verify this is not a security vulnerability"
                    })

        return findings
