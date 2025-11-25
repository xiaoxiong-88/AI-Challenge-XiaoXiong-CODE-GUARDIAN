#!/usr/bin/env python3
"""
增强型混合分析Agent
结合传统代码扫描工具和AI分析能力
"""

import asyncio
import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent
from services.traditional_scanner_service import TraditionalScannerService, ScanResult
from services.vectordb_service import VectorDBService
from services.llm_service import LLMService
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class HybridAnalysisResult:
    """混合分析结果"""
    traditional_issues: List[Dict[str, Any]]
    ai_analysis: Dict[str, Any]
    correlation_analysis: Dict[str, Any]
    final_recommendations: List[Dict[str, Any]]
    confidence_score: float
    processing_time: float


class EnhancedHybridAgent(BaseAgent):
    """增强型混合分析Agent"""
    
    def __init__(self, agent_id: str = "enhanced_hybrid_agent"):
        super().__init__(agent_id)
        self.agent_id = agent_id
        self.agent_name = "EnhancedHybridAgent"
        self.llm_service = LLMService()
        self.traditional_scanner = TraditionalScannerService()
        self.vector_db = VectorDBService()
        
        # 分析配置
        self.enable_traditional_scan = True
        self.enable_ai_analysis = True
        self.enable_knowledge_search = True
        self.correlation_threshold = 0.7
        
        logger.info(f"增强型混合分析Agent {agent_id} 初始化完成")
    
    async def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行分析（实现基类抽象方法）"""
        code_content = context.get('code_content', '')
        file_path = context.get('file_path', '')
        return await self.analyze_code_async(code_content, file_path, context)
    
    async def analyze_code_async(self, code_content: str, file_path: str = "",
                               context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """异步代码分析"""
        start_time = time.time()
        
        try:
            # 并行执行传统扫描和AI分析
            traditional_task = None
            ai_task = None
            knowledge_task = None
            
            if self.enable_traditional_scan:
                traditional_task = asyncio.create_task(
                    self._run_traditional_scan(code_content, file_path)
                )
            
            if self.enable_ai_analysis:
                ai_task = asyncio.create_task(
                    self._run_ai_analysis(code_content, file_path, context)
                )
            
            if self.enable_knowledge_search:
                knowledge_task = asyncio.create_task(
                    self._search_knowledge_base(code_content)
                )
            
            # 等待所有任务完成
            results = {}
            if traditional_task:
                results['traditional'] = await traditional_task
            if ai_task:
                results['ai'] = await ai_task
            if knowledge_task:
                results['knowledge'] = await knowledge_task
            
            # 执行相关性分析
            correlation_result = await self._perform_correlation_analysis(results)
            
            # 生成最终建议
            recommendations = await self._generate_final_recommendations(results, correlation_result)
            
            # 计算置信度分数
            confidence_score = self._calculate_confidence_score(results, correlation_result)
            
            processing_time = time.time() - start_time
            
            # 构建最终结果
            hybrid_result = HybridAnalysisResult(
                traditional_issues=results.get('traditional', {}).get('issues', []),
                ai_analysis=results.get('ai', {}),
                correlation_analysis=correlation_result,
                final_recommendations=recommendations,
                confidence_score=confidence_score,
                processing_time=processing_time
            )
            
            return self._format_result(hybrid_result)
            
        except Exception as e:
            logger.error(f"混合分析失败: {e}")
            return {
                "error": f"混合分析失败: {str(e)}",
                "agent": self.agent_name,
                "timestamp": datetime.now().isoformat()
            }
    
    async def _run_traditional_scan(self, code_content: str, file_path: str) -> Dict[str, Any]:
        """运行传统代码扫描"""
        try:
            # 使用传统扫描服务
            scan_results = self.traditional_scanner.scan_code(
                file_path=file_path,
                code_content=code_content
            )
            
            # 转换为AI格式
            ai_format = self.traditional_scanner.convert_to_ai_format(scan_results)
            
            logger.info(f"传统扫描完成，发现 {len(scan_results)} 个问题")
            return ai_format
            
        except Exception as e:
            logger.error(f"传统扫描失败: {e}")
            return {"tool_name": "TraditionalScannerService", "issues": [], "error": str(e)}
    
    async def _run_ai_analysis(self, code_content: str, file_path: str, 
                            context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """运行AI分析"""
        try:
            # 构建AI分析提示
            analysis_prompt = self._build_analysis_prompt(code_content, file_path, context)
            
            # 调用LLM进行分析
            llm_response = await self.llm_service.generate_response(analysis_prompt)
            
            # 解析LLM响应
            ai_analysis = self._parse_llm_response(llm_response)
            
            logger.info("AI分析完成")
            return ai_analysis
            
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            return {"issues": [], "error": str(e)}
    
    async def _search_knowledge_base(self, code_content: str) -> Dict[str, Any]:
        """搜索知识库"""
        try:
            # 提取代码特征用于搜索
            code_features = self._extract_code_features(code_content)
            
            # 搜索相关知识
            knowledge_results = []
            for feature in code_features[:3]:  # 限制搜索次数
                results = self.vector_db.search_knowledge(feature, top_k=2)
                knowledge_results.extend(results)
            
            # 去重
            unique_results = []
            seen_ids = set()
            for result in knowledge_results:
                result_id = result.get("metadata", {}).get("id", "")
                if result_id not in seen_ids:
                    unique_results.append(result)
                    seen_ids.add(result_id)
            
            logger.info(f"知识库搜索完成，找到 {len(unique_results)} 个相关条目")
            return {"knowledge_entries": unique_results}
            
        except Exception as e:
            logger.error(f"知识库搜索失败: {e}")
            return {"knowledge_entries": [], "error": str(e)}
    
    async def _perform_correlation_analysis(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """执行相关性分析"""
        correlation = {
            "matched_issues": [],
            "conflicting_issues": [],
            "complementary_findings": [],
            "enhanced_insights": []
        }
        
        try:
            traditional_issues = results.get('traditional', {}).get('issues', [])
            ai_issues = results.get('ai', {}).get('issues', [])
            knowledge_entries = results.get('knowledge', {}).get('knowledge_entries', [])
            
            # 分析传统扫描和AI分析的相关性
            correlation.update(
                self._correlate_traditional_and_ai(traditional_issues, ai_issues)
            )
            
            # 结合知识库增强分析
            correlation.update(
                self._enhance_with_knowledge(correlation, knowledge_entries)
            )
            
            logger.info("相关性分析完成")
            return correlation
            
        except Exception as e:
            logger.error(f"相关性分析失败: {e}")
            return correlation
    
    def _correlate_traditional_and_ai(self, traditional_issues: List[Dict], 
                                    ai_issues: List[Dict]) -> Dict[str, Any]:
        """关联传统扫描和AI分析结果"""
        correlation = {
            "matched_issues": [],
            "conflicting_issues": [],
            "complementary_findings": []
        }
        
        # 简单的匹配算法（基于位置和严重程度）
        for trad_issue in traditional_issues:
            trad_line = trad_issue.get('line', 0)
            trad_severity = trad_issue.get('severity', '')
            
            # 查找匹配的AI问题
            for ai_issue in ai_issues:
                ai_line = ai_issue.get('line', 0)
                ai_severity = ai_issue.get('severity', '')
                
                # 位置接近且严重程度相似
                if abs(trad_line - ai_line) <= 2 and trad_severity == ai_severity:
                    correlation["matched_issues"].append({
                        "traditional": trad_issue,
                        "ai": ai_issue,
                        "match_type": "location_severity"
                    })
                    break
        
        # 查找互补发现
        trad_categories = set(issue.get('category', '') for issue in traditional_issues)
        ai_categories = set(issue.get('category', '') for issue in ai_issues)
        
        complementary_categories = ai_categories - trad_categories
        for category in complementary_categories:
            category_issues = [issue for issue in ai_issues if issue.get('category') == category]
            correlation["complementary_findings"].extend(category_issues)
        
        return correlation
    
    def _enhance_with_knowledge(self, correlation: Dict[str, Any], 
                              knowledge_entries: List[Dict]) -> Dict[str, Any]:
        """用知识库增强分析"""
        enhanced_insights = []
        
        for entry in knowledge_entries:
            metadata = entry.get('metadata', {})
            entry_title = metadata.get('title', '')
            entry_severity = metadata.get('severity', '')
            
            # 查找相关问题
            for matched in correlation.get('matched_issues', []):
                trad_issue = matched.get('traditional', {})
                if trad_issue.get('severity') == entry_severity:
                    enhanced_insights.append({
                        "knowledge_entry": metadata,
                        "matched_issue": matched,
                        "enhancement_type": "severity_match"
                    })
        
        return {"enhanced_insights": enhanced_insights}
    
    async def _generate_final_recommendations(self, results: Dict[str, Any], 
                                           correlation: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成最终建议"""
        recommendations = []
        
        try:
            # 基于匹配问题生成高优先级建议
            for matched in correlation.get('matched_issues', []):
                trad_issue = matched.get('traditional', {})
                ai_issue = matched.get('ai', {})
                
                if trad_issue.get('severity') in ['high', 'critical']:
                    recommendation = {
                        "priority": "high",
                        "type": "matched_issue",
                        "description": f"{trad_issue.get('message')} (由{trad_issue.get('tool')}和AI同时发现)",
                        "suggestion": ai_issue.get('suggestion', trad_issue.get('suggestion', '')),
                        "confidence": 0.9,
                        "sources": ["traditional_scan", "ai_analysis"]
                    }
                    recommendations.append(recommendation)
            
            # 基于互补发现生成建议
            for complementary in correlation.get('complementary_findings', []):
                recommendation = {
                    "priority": "medium",
                    "type": "complementary_finding",
                    "description": complementary.get('message', ''),
                    "suggestion": complementary.get('suggestion', ''),
                    "confidence": 0.7,
                    "sources": ["ai_analysis"]
                }
                recommendations.append(recommendation)
            
            # 基于知识库增强生成建议
            for enhanced in correlation.get('enhanced_insights', []):
                knowledge = enhanced.get('knowledge_entry', {})
                recommendation = {
                    "priority": "medium",
                    "type": "knowledge_enhanced",
                    "description": f"基于知识库建议: {knowledge.get('title', '')}",
                    "suggestion": knowledge.get('description', ''),
                    "confidence": 0.8,
                    "sources": ["knowledge_base"]
                }
                recommendations.append(recommendation)
            
            # 按优先级排序
            priority_order = {"high": 3, "medium": 2, "low": 1}
            recommendations.sort(key=lambda x: priority_order.get(x.get('priority', 'low'), 0), reverse=True)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成最终建议失败: {e}")
            return []
    
    def _calculate_confidence_score(self, results: Dict[str, Any], correlation: Dict[str, Any]) -> float:
        """计算置信度分数"""
        score = 0.0
        
        try:
            # 基础分数
            score += 0.3  # 基础分
            
            # 传统扫描贡献
            trad_issues = results.get('traditional', {}).get('issues', [])
            if trad_issues:
                score += 0.2
            
            # AI分析贡献
            ai_issues = results.get('ai', {}).get('issues', [])
            if ai_issues:
                score += 0.2
            
            # 匹配问题贡献
            matched_count = len(correlation.get('matched_issues', []))
            score += min(matched_count * 0.1, 0.2)
            
            # 知识库贡献
            enhanced_count = len(correlation.get('enhanced_insights', []))
            score += min(enhanced_count * 0.05, 0.1)
            
            return min(score, 1.0)
            
        except Exception as e:
            logger.error(f"计算置信度分数失败: {e}")
            return 0.5
    
    def _build_analysis_prompt(self, code_content: str, file_path: str, 
                             context: Optional[Dict[str, Any]]) -> str:
        """构建AI分析提示"""
        prompt = f"""
请对以下代码进行深入的AI分析：

文件路径: {file_path}

代码内容:
```python
{code_content}
```

请从以下角度进行分析：
1. 代码质量和最佳实践
2. 潜在的逻辑错误
3. 安全漏洞
4. 性能优化建议
5. 代码可维护性

请以JSON格式返回分析结果，包含以下字段：
- issues: 问题列表，每个问题包含type, severity, message, suggestion, line等字段
- summary: 整体分析总结
- recommendations: 具体的改进建议

请确保分析结果准确且具有可操作性。
"""
        return prompt
    
    def _parse_llm_response(self, llm_response: str) -> Dict[str, Any]:
        """解析LLM响应"""
        try:
            # 尝试解析JSON
            if llm_response.strip().startswith('{'):
                return json.loads(llm_response)
            else:
                # 如果不是JSON，尝试提取JSON部分
                import re
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    # 返回默认结构
                    return {
                        "issues": [],
                        "summary": llm_response,
                        "recommendations": []
                    }
        except Exception as e:
            logger.error(f"解析LLM响应失败: {e}")
            return {"issues": [], "summary": llm_response, "recommendations": []}
    
    def _extract_code_features(self, code_content: str) -> List[str]:
        """提取代码特征用于知识库搜索"""
        features = []
        
        # 提取关键词
        keywords = ['import', 'def', 'class', 'if', 'for', 'while', 'try', 'except', 'raise']
        for keyword in keywords:
            if keyword in code_content.lower():
                features.append(keyword)
        
        # 提取常见模式
        patterns = [
            'sql', 'query', 'database', 'connection', 'password', 'secret', 'key',
            'input', 'validation', 'error', 'exception', 'loop', 'recursion'
        ]
        for pattern in patterns:
            if pattern in code_content.lower():
                features.append(pattern)
        
        return features
    
    def _format_result(self, hybrid_result: HybridAnalysisResult) -> Dict[str, Any]:
        """格式化最终结果"""
        return {
            "agent": self.agent_name,
            "analysis_type": "hybrid",
            "timestamp": datetime.now().isoformat(),
            "processing_time": hybrid_result.processing_time,
            "confidence_score": hybrid_result.confidence_score,
            "summary": {
                "traditional_issues_count": len(hybrid_result.traditional_issues),
                "ai_issues_count": len(hybrid_result.ai_analysis.get('issues', [])),
                "matched_issues_count": len(hybrid_result.correlation_analysis.get('matched_issues', [])),
                "total_recommendations": len(hybrid_result.final_recommendations)
            },
            "traditional_analysis": {
                "issues": hybrid_result.traditional_issues,
                "available_tools": self.traditional_scanner.get_available_tools()
            },
            "ai_analysis": hybrid_result.ai_analysis,
            "correlation_analysis": hybrid_result.correlation_analysis,
            "recommendations": hybrid_result.final_recommendations,
            "metadata": {
                "enable_traditional_scan": self.enable_traditional_scan,
                "enable_ai_analysis": self.enable_ai_analysis,
                "enable_knowledge_search": self.enable_knowledge_search,
                "correlation_threshold": self.correlation_threshold
            }
        }
    
    def get_agent_info(self) -> Dict[str, Any]:
        """获取Agent信息"""
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "agent_type": "enhanced_hybrid",
            "capabilities": [
                "traditional_code_scanning",
                "ai_analysis",
                "knowledge_base_integration",
                "correlation_analysis",
                "recommendation_generation"
            ],
            "available_traditional_tools": self.traditional_scanner.get_available_tools(),
            "configuration": {
                "enable_traditional_scan": self.enable_traditional_scan,
                "enable_ai_analysis": self.enable_ai_analysis,
                "enable_knowledge_search": self.enable_knowledge_search,
                "correlation_threshold": self.correlation_threshold
            }
        }