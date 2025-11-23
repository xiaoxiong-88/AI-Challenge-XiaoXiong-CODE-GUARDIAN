from typing import Dict, Any, List
from datetime import datetime
from utils.logger import logger


class SynthesizerAgent:
    """汇总决策Agent - 聚合所有Agent的发现"""

    def __init__(self):
        self.name = "Synthesizer"
        self.logger = logger

    async def synthesize(self, agent_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """汇总所有Agent的发现"""
        try:
            all_findings = []
            errors = []

            for result in agent_results:
                if "error" in result:
                    errors.append({
                        "agent": result.get("agent"),
                        "error": result["error"]
                    })
                else:
                    findings = result.get("findings", [])
                    for finding in findings:
                        finding["_agent"] = result.get("agent")
                    all_findings.extend(findings)

            # 去重和聚类
            deduplicated = self._deduplicate(all_findings)

            # 优先级排序
            sorted_findings = self._prioritize(deduplicated)

            # 生成汇总报告
            report = self._generate_report(sorted_findings, errors)

            return {
                "status": "completed",
                "findings_count": len(sorted_findings),
                "findings": sorted_findings,
                "report": report,
                "errors": errors,
            }

        except Exception as e:
            self.logger.error(f"Error in synthesize: {str(e)}")
            return {
                "status": "error",
                "error": str(e),
            }

    def _deduplicate(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重 - 合并相同或相似的发现"""
        seen = {}
        deduplicated = []

        for finding in findings:
            # 获取行号，确保是可哈希的类型
            line = finding.get("line")
            if isinstance(line, list):
                # 如果是列表，转换为字符串表示
                line = str(sorted(line))
            elif line is None:
                line = "unknown"
            
            # 使用行号和消息作为key
            key = (line, finding.get("message", "")[:50])

            if key not in seen:
                seen[key] = finding
                deduplicated.append(finding)

        self.logger.info(f"Deduplicated from {len(findings)} to {len(deduplicated)} findings")
        return deduplicated

    def _prioritize(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """优先级排序"""
        severity_order = {
            "critical": 0,
            "high": 1,
            "major": 2,
            "medium": 3,
            "minor": 4,
            "warning": 5,
            "info": 6
        }

        def get_priority(finding):
            severity = finding.get("severity", "info").lower()
            return severity_order.get(severity, 99)

        sorted_findings = sorted(findings, key=get_priority)
        return sorted_findings

    def _generate_report(self, findings: List[Dict[str, Any]], errors: List[Dict[str, Any]]) -> str:
        """生成人类可读的报告"""
        self.logger.info(f"Generating report with {len(findings)} findings and {len(errors)} errors")
        
        report = "# 📋 代码审查报告\n\n"
        report += f"- **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"- **发现问题数量**: {len(findings)}\n"
        report += f"- **审查状态**: {'完成' if not errors else '部分完成'}\n\n"

        # 检查是否有实际内容（排除占位符数据）
        has_real_content = self._has_real_findings(findings)
        
        if not has_real_content and not errors:
            report += "❌ **审查错误：未能读取到有效内容**\n\n"
            report += "### 🚨 错误详情\n"
            report += "- 代码差异内容为空或格式不正确\n"
            report += "- 请检查PR是否包含有效的代码变更\n"
            report += "- 确保代码差异格式正确\n\n"
            report += "### 📝 建议操作\n"
            report += "- 重新提交包含实际代码变更的PR\n"
            report += "- 检查仓库配置和访问权限\n"
            report += "- 联系系统管理员进行故障排查\n"
        elif not findings and not errors:
            report += "✅ **未发现任何问题！** 您的代码看起来很棒！\n\n"
            report += "### 📊 审查摘要\n"
            report += "- 所有Agent都已完成审查\n"
            report += "- 未发现代码质量问题\n"
            report += "- 代码符合最佳实践\n\n"
            report += "### 🎉 建议\n"
            report += "- 继续保持良好的编码习惯\n"
            report += "- 定期进行代码审查\n"
            report += "- 关注最新的安全最佳实践\n"
        else:
            # 按严重程度分类
            by_severity = {}
            for finding in findings:
                severity = finding.get("severity", "unknown")
                if severity not in by_severity:
                    by_severity[severity] = []
                by_severity[severity].append(finding)

            # 生成报告头部信息
            report += "## 🔍 审查发现\n\n"
            
            # 按严重程度排序显示
            severity_order = ["critical", "high", "major", "medium", "minor", "warning", "info"]
            for severity in severity_order:
                if severity in by_severity:
                    severity_names = {
                        "critical": "严重",
                        "high": "高",
                        "major": "主要",
                        "medium": "中等",
                        "minor": "轻微",
                        "warning": "警告",
                        "info": "信息"
                    }
                    
                    severity_emojis = {
                        "critical": "🚨",
                        "high": "⚠️",
                        "major": "🔴",
                        "medium": "🟡",
                        "minor": "🟢",
                        "warning": "💡",
                        "info": "ℹ️"
                    }
                    
                    severity_name = severity_names.get(severity, severity)
                    severity_emoji = severity_emojis.get(severity, "📌")
                    report += f"### {severity_emoji} {severity_name}级别问题 ({len(by_severity[severity])}个)\n\n"

                    for i, finding in enumerate(by_severity[severity], 1):
                        # 获取问题标题，如果没有message则使用description作为标题
                        message = finding.get('message', '') or finding.get('description', '') or '未命名问题'
                        report += f"#### {i}. {message}\n"
                        report += f"- **审查Agent**: {self._translate_agent_name(finding.get('_agent', '未知'))}\n"
                        report += f"- **严重程度**: {severity_emoji} {severity_name}\n"

                        if "line" in finding and finding['line']:
                            line_number = finding['line']
                            # 处理特殊情况：-1表示全文件级别问题
                            if line_number == -1:
                                report += f"- **影响范围**: 整个文件\n"
                            elif str(line_number).lower() not in ['n/a', 'none', '']:
                                report += f"- **代码行数**: {line_number}\n"

                        if "description" in finding and finding['description']:
                            report += f"- **详细描述**: {self._translate_to_chinese(finding['description'])}\n"

                        if "suggestion" in finding and finding['suggestion']:
                            report += f"- **改进建议**: {self._translate_to_chinese(finding['suggestion'])}\n"

                        if "remediation" in finding and finding['remediation']:
                            report += f"- **修复方案**: {self._translate_to_chinese(finding['remediation'])}\n"

                        if "impact" in finding and finding['impact']:
                            report += f"- **影响范围**: {self._translate_to_chinese(finding['impact'])}\n"
                        
                        report += "\n"  # 每个问题之间添加空行

        if errors:
            report += "\n\n## ⚠️ 审查过程中的错误\n"
            for error in errors:
                report += f"- **{error['agent']}**: {error['error']}\n"

        # 添加总结
        report += "\n\n---\n"
        report += "*此报告由Code-Guardian自动生成*"

        self.logger.info(f"Report generated with length: {len(report)} characters")
        return report

    def _translate_agent_name(self, agent_name: str) -> str:
        """翻译Agent名称为中文"""
        agent_names = {
            "Static Analyst": "静态分析Agent",
            "Security Expert": "安全专家Agent",
            "Logic Reviewer": "逻辑审查Agent",
            "Synthesizer": "汇总Agent"
        }
        return agent_names.get(agent_name, agent_name)

    def _translate_to_chinese(self, text: str) -> str:
        """处理文本内容，确保格式正确"""
        if not text:
            return text
        
        # 由于LLM现在直接生成中文内容，主要进行格式清理
        return self._clean_text_format(text)
    
    def _clean_text_format(self, text: str) -> str:
        """清理文本格式，确保显示正确"""
        import re
        
        # 移除多余的空格
        text = re.sub(r'\s+', ' ', text).strip()
        
        # 修复中文之间的空格
        text = re.sub(r'([\u4e00-\u9fff])\s+([\u4e00-\u9fff])', r'\1\2', text)
        
        # 确保中文和英文/技术术语之间有空格（如果需要的话）
        text = re.sub(r'([\u4e00-\u9fff])([A-Z]{2,})', r'\1 \2', text)  # 中文后跟大写缩写
        text = re.sub(r'([A-Z]{2,})([\u4e00-\u9fff])', r'\1 \2', text)  # 大写缩写后跟中文
        
        return text

    def _contains_english_words(self, text: str) -> bool:
        """检查文本是否还包含英文单词"""
        # 检查是否包含英文字母，但排除常见的技术术语和数字
        import re
        # 排除常见的技术术语、数字、API名称等
        excluded_patterns = [
            r'\b\d+\b',  # 数字
            r'\b[A-Z]{2,}\b',  # 大写缩写如API, SQL, XSS等
            r'\b\w+\.\w+\b',  # 带点的标识符如 os.path
            r'\b\w+\(\w*\)',  # 函数调用
            r'\b[A-Za-z_][A-Za-z0-9_]*\b',  # 变量名和函数名
        ]
        
        # 先排除技术术语
        filtered_text = text
        for pattern in excluded_patterns:
            filtered_text = re.sub(pattern, '', filtered_text)
        
        # 检查是否还有英文单词
        return bool(re.search(r'[a-zA-Z]', filtered_text))
    
    def _clean_translation_result(self, text: str) -> str:
        """清理翻译结果，移除多余的空格和标点符号"""
        if not text:
            return text
    
    def _has_real_findings(self, findings: List[Dict[str, Any]]) -> bool:
        """检查是否有真实的发现，排除占位符数据"""
        if not findings:
            return False
            
        # 如果有findings，并且不是明显的占位符，就认为有效
        real_findings_count = 0
        for finding in findings:
            # 检查是否有基本的有效内容
            message = finding.get("message", "").strip()
            description = finding.get("description", "").strip()
            
            # 如果有message或description，就认为是有效的
            if message or description:
                real_findings_count += 1
        
        self.logger.info(f"Real findings detected: {real_findings_count} out of {len(findings)}")
        return real_findings_count > 0
        
        import re
        
        # 移除多余的空格
        text = re.sub(r'\s+', ' ', text).strip()
        
        # 修复中英文之间的空格问题
        text = re.sub(r'([a-zA-Z])\s+([^\w\s])', r'\1\2', text)  # 英文后跟标点
        text = re.sub(r'([^\w\s])\s+([a-zA-Z])', r'\1 \2', text)  # 标点后跟英文
        
        # 修复中文之间的空格
        text = re.sub(r'([\u4e00-\u9fff])\s+([\u4e00-\u9fff])', r'\1\2', text)
        
        # 确保中文和英文之间有空格（如果还有英文的话）
        text = re.sub(r'([\u4e00-\u9fff])([a-zA-Z])', r'\1 \2', text)
        text = re.sub(r'([a-zA-Z])([\u4e00-\u9fff])', r'\1 \2', text)
        
        return text
