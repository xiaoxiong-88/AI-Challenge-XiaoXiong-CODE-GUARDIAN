from typing import Dict, List, Optional


class PromptBuilder:
    """构建审查任务的上下文Prompt"""

    @staticmethod
    def build_review_context(
            diff: str,
            pr_title: str,
            pr_description: str,
            file_path: str,
            language: str,
            related_docs: Optional[List[str]] = None,
    ) -> str:
        """构建丰富上下文的Prompt"""

        context = f"""
# Code Review Task

## PR Information
- **Title**: {pr_title}
- **Description**: {pr_description}
- **File**: {file_path}
- **Language**: {language}

## Code Changes (Diff)

{diff}

"""

        if related_docs:
            context += "## Related Documentation\n"
            for doc in related_docs:
                context += f"- {doc}\n"

        return context

    @staticmethod
    def build_static_analyst_prompt(context: str) -> str:
        """静态分析师的Prompt"""
        return f"""{context}

## Task: Static Analysis
请分析上述代码变更，重点关注以下方面：
1. **语法错误**: 任何无效的语法或语言违规
2. **导入/依赖问题**: 缺失、未使用或冲突的导入
3. **代码风格**: 格式化、命名约定、缩进问题
4. **代码异味**: 重复代码、过于复杂的表达式、魔数
5. **类型问题**: 类型不匹配、缺失的类型提示

请使用以下JSON结构返回发现的问题：
{{
    "issues": [
        {{
            "type": "syntax|import|style|smell|type",
            "severity": "error|warning|info",
            "line": <line_number>,
            "message": "<简洁的问题标题，一句话概括问题>",
            "description": "<详细的技术分析，包括：具体位置、错误原因、最佳实践建议等>",
            "suggestion": "<修复建议>"
        }}
    ],
    "summary": "<简要总结>"
}}

注意：
1. 所有字段内容请使用中文填写
2. message字段：简洁的问题标题，一句话概括问题
3. description字段：详细的技术分析，包含具体位置、错误原因、最佳实践建议等，与message不重复
4. line字段必须填写具体的行号，不要填写文件名
5. 对于全文件级别的问题，line字段填写"-1"
"""

    @staticmethod
    def build_logic_reviewer_prompt(context: str) -> str:
        """逻辑审查员的Prompt"""
        return f"""{context}

## Task: Logic Review
请分析代码逻辑，重点关注以下方面：
1. **算法正确性**: 算法是否达到了预期目的？
2. **边界情况**: 是否处理了边界条件和边缘情况？
3. **业务逻辑**: 代码是否与PR描述的意图相符？
4. **数据流**: 是否存在数据流问题或逻辑不一致？
5. **性能**: 是否存在明显的性能问题（例如O(n²)循环）？

请使用以下JSON结构返回发现的问题：
{{
    "issues": [
        {{
            "type": "algorithm|edge_case|business_logic|data_flow|performance",
            "severity": "critical|major|minor",
            "line": <line_number>,
            "message": "<简洁的问题标题，一句话概括问题>",
            "description": "<详细的技术分析，包括：问题背景、技术原理、具体表现、性能影响、错误场景等>",
            "impact": "<潜在影响>",
            "suggestion": "<改进建议>"
        }}
    ],
    "summary": "<分析总结>"
}}

注意：
1. 所有字段内容请使用中文填写
2. message字段：简洁的问题标题，一句话概括问题
3. description字段：详细的技术分析，包含问题背景、技术原理、具体表现、性能影响、错误场景等，与message不重复
4. line字段必须填写具体的行号，不要填写文件名
5. 对于全算法级别的问题，line字段填写"-1"
"""

    @staticmethod
    def build_security_expert_prompt(context: str) -> str:
        """安全专家的Prompt"""
        return f"""{context}

## Task: Security Analysis
请检查安全漏洞，重点关注以下方面：
1. **注入攻击**: SQL注入、命令注入、模板注入
2. **认证/授权**: 不当的访问控制
3. **敏感数据**: 硬编码的密钥、暴露的凭据
4. **加密**: 弱加密、不当的密钥处理
5. **XSS/CSRF**: 跨站攻击
6. **依赖项**: 已知存在漏洞的库
7. **输入验证**: 缺失或不充分的输入验证

请使用以下JSON结构返回发现的漏洞：
{{
    "vulnerabilities": [
        {{
            "type": "injection|auth|secrets|crypto|xss|dependencies|validation",
            "severity": "critical|high|medium",
            "line": <line_number>,
            "message": "<简洁的问题标题，一句话概括问题>",
            "description": "<详细的技术分析，包括：漏洞原理、攻击向量、影响范围、技术细节等>",
            "owasp_category": "<OWASP_Top_10分类>",
            "remediation": "<修复建议>"
        }}
    ],
    "summary": "<安全评估>"
}}

注意：
1. 所有字段内容请使用中文填写
2. message字段：简洁的问题标题，一句话概括问题
3. description字段：详细的技术分析，包含漏洞原理、攻击向量、影响范围、技术细节等，与message不重复
4. line字段必须填写具体的行号，不要填写文件名
5. 对于依赖项漏洞，line字段填写"-1"
"""
