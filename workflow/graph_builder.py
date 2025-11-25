import asyncio
import time
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from workflow.state import ReviewState
from agents.static_analyst import StaticAnalystAgent
from agents.logic_reviewer import LogicReviewerAgent
from agents.security_expert import SecurityExpertAgent
from agents.synthesizer import SynthesizerAgent
from agents.enhanced_hybrid_agent import EnhancedHybridAgent
from services.traditional_scanner_service import TraditionalScannerService
from services.mcp_tool_service import MCPToolService
from services.vectordb_service import VectorDBService
from utils.logger import logger


class ReviewGraphBuilder:
    """构建审查工作流图"""

    def __init__(self):
        # 基础Agent（保持向后兼容）
        self.static_analyst = StaticAnalystAgent()
        self.logic_reviewer = LogicReviewerAgent()
        self.security_expert = SecurityExpertAgent()
        self.synthesizer = SynthesizerAgent()
        
        # 增强功能Agent
        self.enhanced_hybrid_agent = EnhancedHybridAgent()
        self.traditional_scanner = TraditionalScannerService()
        self.mcp_tool_service = MCPToolService()
        self.vector_db = VectorDBService()
        
        self.logger = logger

    def build_graph(self):
        """构建LangGraph工作流"""
        workflow = StateGraph(ReviewState)

        # 添加节点
        workflow.add_node("preprocess", self.preprocess_node)
        workflow.add_node("static_analysis", self.static_analysis_node)
        workflow.add_node("security_analysis", self.security_analysis_node)
        workflow.add_node("logic_review", self.logic_review_node)
        workflow.add_node("enhanced_hybrid_analysis", self.enhanced_hybrid_analysis_node)
        workflow.add_node("mcp_tools_analysis", self.mcp_tools_analysis_node)
        workflow.add_node("synthesize", self.synthesize_node)

        # 添加边
        workflow.set_entry_point("preprocess")

        workflow.add_edge("preprocess", "static_analysis")
        workflow.add_edge("preprocess", "security_analysis")
        workflow.add_edge("preprocess", "enhanced_hybrid_analysis")
        workflow.add_edge("preprocess", "mcp_tools_analysis")

        workflow.add_edge("static_analysis", "logic_review")
        workflow.add_edge("security_analysis", "logic_review")
        workflow.add_edge("enhanced_hybrid_analysis", "logic_review")
        workflow.add_edge("mcp_tools_analysis", "logic_review")

        workflow.add_edge("logic_review", "synthesize")

        workflow.add_edge("synthesize", END)

        return workflow.compile()

    async def preprocess_node(self, state: ReviewState) -> ReviewState:
        """预处理节点"""
        self.logger.info(f"Starting preprocessing for PR #{state.pr_number}")
        state.start_time = time.time()

        # 检查diff内容是否为空
        diff = state.diff
        if not diff or diff.strip() == "":
            self.logger.error("Empty diff content detected")
            state.error = "代码差异内容为空，无法进行分析"
            return state
        
        # 检查diff格式是否有效
        if not self._is_valid_diff(diff):
            self.logger.error("Invalid diff format detected")
            state.error = "代码差异格式不正确，请检查PR内容"
            return state

        # 后续节点可以使用这些信息
        return state

    async def static_analysis_node(self, state: ReviewState) -> ReviewState:
        """静态分析节点"""
        self.logger.info("Running static analysis...")

        # 检查预处理是否有错误
        if hasattr(state, 'error') and state.error:
            self.logger.warning(f"Skipping static analysis due to preprocessing error: {state.error}")
            state.static_analysis_result = {
                "findings": [],
                "error": f"预处理失败: {state.error}"
            }
            return state

        try:
            context = {
                "diff": state.diff,
                "pr_title": state.pr_title,
                "pr_description": state.pr_description,
                "file_path": state.files[0].get("filename") if state.files else "unknown",
                "language": "python",  # 可以根据文件类型动态判断
            }

            result = await self.static_analyst.analyze(context)
            state.static_analysis_result = result

            self.logger.info(f"Static analysis complete: {len(result.get('findings', []))} issues")

        except Exception as e:
            self.logger.error(f"Error in static analysis: {str(e)}")
            state.static_analysis_result = {"findings": [], "error": str(e)}

        return state

    async def security_analysis_node(self, state: ReviewState) -> ReviewState:
        """安全分析节点"""
        self.logger.info("Running security analysis...")

        # 检查预处理是否有错误
        if hasattr(state, 'error') and state.error:
            self.logger.warning(f"Skipping security analysis due to preprocessing error: {state.error}")
            state.security_analysis_result = {
                "findings": [],
                "error": f"预处理失败: {state.error}"
            }
            return state

        try:
            context = {
                "diff": state.diff,
                "pr_title": state.pr_title,
                "pr_description": state.pr_description,
                "file_path": state.files[0].get("filename") if state.files else "unknown",
                "language": "python",
            }

            result = await self.security_expert.analyze(context)
            state.security_analysis_result = result

            self.logger.info(f"Security analysis complete: {len(result.get('findings', []))} vulnerabilities")

        except Exception as e:
            self.logger.error(f"Error in security analysis: {str(e)}")
            state.security_analysis_result = {"findings": [], "error": str(e)}

        return state

    async def logic_review_node(self, state: ReviewState) -> ReviewState:
        """逻辑审查节点"""
        self.logger.info("Running logic review...")

        # 检查预处理是否有错误
        if hasattr(state, 'error') and state.error:
            self.logger.warning(f"Skipping logic review due to preprocessing error: {state.error}")
            state.logic_review_result = {
                "findings": [],
                "error": f"预处理失败: {state.error}"
            }
            return state

        try:
            previous_findings = []
            if state.static_analysis_result:
                previous_findings.extend(
                    state.static_analysis_result.get("findings", [])
                )

            context = {
                "diff": state.diff,
                "pr_title": state.pr_title,
                "pr_description": state.pr_description,
                "file_path": state.files[0].get("filename") if state.files else "unknown",
                "language": "python",
                "previous_findings": previous_findings,
            }

            result = await self.logic_reviewer.analyze(context)
            state.logic_review_result = result

            self.logger.info(f"Logic review complete: {len(result.get('findings', []))} issues")

        except Exception as e:
            self.logger.error(f"Error in logic review: {str(e)}")
            state.logic_review_result = {"findings": [], "error": str(e)}

        return state

    async def synthesize_node(self, state: ReviewState) -> ReviewState:
        """汇总节点"""
        self.logger.info("Synthesizing results...")

        try:
            agent_results = []

            # 基础Agent结果
            if state.static_analysis_result:
                agent_results.append(state.static_analysis_result)

            if state.security_analysis_result:
                agent_results.append(state.security_analysis_result)

            if state.logic_review_result:
                agent_results.append(state.logic_review_result)

            # 增强功能结果
            if hasattr(state, 'enhanced_hybrid_result') and state.enhanced_hybrid_result:
                agent_results.append(state.enhanced_hybrid_result)

            if hasattr(state, 'mcp_tools_result') and state.mcp_tools_result:
                # 转换MCP工具结果为标准格式
                mcp_findings = []
                if state.mcp_tools_result.get("results"):
                    for tool_result in state.mcp_tools_result["results"]:
                        if tool_result.success:
                            # 将MCP工具结果转换为findings格式
                            if tool_result.tool_name == "CodeMetricsAnalyzer":
                                metrics = tool_result.result
                                if metrics.get("cyclomatic_complexity", 0) > 10:
                                    mcp_findings.append({
                                        "type": "complexity",
                                        "severity": "medium",
                                        "message": f"高圈复杂度: {metrics.get('cyclomatic_complexity', 0)}",
                                        "suggestion": "考虑重构以降低复杂度"
                                    })
                                if metrics.get("maintainability_index", 100) < 50:
                                    mcp_findings.append({
                                        "type": "maintainability",
                                        "severity": "low",
                                        "message": f"低可维护性指数: {metrics.get('maintainability_index', 0):.1f}",
                                        "suggestion": "改进代码结构和文档"
                                    })
                            elif tool_result.tool_name == "FileSystemScanner":
                                scan_data = tool_result.result
                                if scan_data.get("total_files", 0) > 100:
                                    mcp_findings.append({
                                        "type": "architecture",
                                        "severity": "low",
                                        "message": f"大文件数量: {scan_data.get('total_files', 0)}",
                                        "suggestion": "考虑模块化重构"
                                    })
                
                agent_results.append({
                    "tool_name": "MCPToolsService",
                    "findings": mcp_findings,
                    "summary": f"MCP工具分析完成，发现{len(mcp_findings)}个问题"
                })

            result = await self.synthesizer.synthesize(agent_results)
            state.synthesis_result = result
            state.final_report = result.get("report", "")

            state.end_time = time.time()
            duration = state.end_time - state.start_time

            self.logger.info(f"Review completed in {duration:.2f}s")

        except Exception as e:
            self.logger.error(f"Error in synthesis: {str(e)}")
            state.synthesis_result = {"status": "error", "error": str(e)}

        return state

    async def enhanced_hybrid_analysis_node(self, state: ReviewState) -> ReviewState:
        """增强型混合分析节点"""
        self.logger.info("Running enhanced hybrid analysis...")

        # 检查预处理是否有错误
        if hasattr(state, 'error') and state.error:
            self.logger.warning(f"Skipping enhanced hybrid analysis due to preprocessing error: {state.error}")
            state.enhanced_hybrid_result = {
                "findings": [],
                "error": f"预处理失败: {state.error}"
            }
            return state

        try:
            # 提取代码内容用于分析
            diff_content = state.diff
            file_path = state.files[0].get("filename", "unknown") if state.files else "unknown"
            
            # 使用增强型混合分析Agent
            context = {
                "code_content": diff_content,
                "file_path": file_path,
                "pr_title": state.pr_title,
                "pr_description": state.pr_description
            }

            result = await self.enhanced_hybrid_agent.analyze(context)
            state.enhanced_hybrid_result = result

            self.logger.info(f"Enhanced hybrid analysis complete: {len(result.get('recommendations', []))} recommendations")

        except Exception as e:
            self.logger.error(f"Error in enhanced hybrid analysis: {str(e)}")
            state.enhanced_hybrid_result = {"findings": [], "error": str(e)}

        return state

    async def mcp_tools_analysis_node(self, state: ReviewState) -> ReviewState:
        """MCP工具分析节点"""
        self.logger.info("Running MCP tools analysis...")

        # 检查预处理是否有错误
        if hasattr(state, 'error') and state.error:
            self.logger.warning(f"Skipping MCP tools analysis due to preprocessing error: {state.error}")
            state.mcp_tools_result = {
                "findings": [],
                "error": f"预处理失败: {state.error}"
            }
            return state

        try:
            # 提取文件路径用于MCP工具分析
            file_path = state.files[0].get("filename", "unknown") if state.files else "unknown"
            
            # 并行执行多个MCP工具
            tool_configs = [
                {
                    "tool_name": "CodeMetricsAnalyzer",
                    "params": {
                        "file_path": file_path,
                        "language": "python"
                    }
                },
                {
                    "tool_name": "FileSystemScanner",
                    "params": {
                        "path": ".",
                        "recursive": False,
                        "file_types": ["py"]
                    }
                }
            ]

            results = await self.mcp_tool_service.execute_multiple_tools(tool_configs)
            state.mcp_tools_result = {
                "results": results,
                "success_count": len([r for r in results if r.success]),
                "total_tools": len(results)
            }

            self.logger.info(f"MCP tools analysis complete: {state.mcp_tools_result['success_count']}/{state.mcp_tools_result['total_tools']} tools succeeded")

        except Exception as e:
            self.logger.error(f"Error in MCP tools analysis: {str(e)}")
            state.mcp_tools_result = {"findings": [], "error": str(e)}

        return state

    def run_review(self, state: ReviewState) -> ReviewState:
        """运行完整的审查流程（同步版本）"""
        try:
            # 转换为字典以供图使用
            state_dict = state.__dict__.copy()
            
            # 运行图（同步调用）
            final_state_dict = self._run_sync(state_dict)
            
            # 转换回ReviewState对象
            final_state = ReviewState(
                repo_name=final_state_dict.get("repo_name", state.repo_name),
                pr_number=final_state_dict.get("pr_number", state.pr_number),
                pr_title=final_state_dict.get("pr_title", state.pr_title),
                pr_description=final_state_dict.get("pr_description", state.pr_description),
                diff=final_state_dict.get("diff", state.diff),
                files=final_state_dict.get("files", state.files),
            )
            
            # 设置结果字段
            final_state.start_time = final_state_dict.get("start_time")
            final_state.static_analysis_result = final_state_dict.get("static_analysis_result")
            final_state.security_analysis_result = final_state_dict.get("security_analysis_result")
            final_state.logic_review_result = final_state_dict.get("logic_review_result")
            final_state.synthesis_result = final_state_dict.get("synthesis_result")
            final_state.final_report = final_state_dict.get("final_report", "")
            final_state.end_time = final_state_dict.get("end_time")
            
            return final_state
            
        except Exception as e:
            self.logger.error(f"Error in run_review: {str(e)}")
            # 返回错误状态
            error_state = ReviewState(
                repo_name=state.repo_name,
                pr_number=state.pr_number,
                pr_title=state.pr_title,
                pr_description=state.pr_description,
                diff=state.diff,
                files=state.files,
            )
            error_state.final_report = f"审查失败: {str(e)}"
            return error_state

    def _run_sync(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """同步运行图"""
        try:
            # 手动执行工作流
            current_state = state_dict.copy()
            
            # 1. 预处理
            current_state = self._preprocess_sync(current_state)
            
            # 2. 并行执行静态分析和安全分析
            static_result = self._static_analysis_sync(current_state)
            security_result = self._security_analysis_sync(current_state)
            
            current_state["static_analysis_result"] = static_result
            current_state["security_analysis_result"] = security_result
            
            # 3. 逻辑审查
            logic_result = self._logic_review_sync(current_state)
            current_state["logic_review_result"] = logic_result
            
            # 4. 汇总
            synthesis_result = self._synthesize_sync(current_state)
            current_state["synthesis_result"] = synthesis_result
            current_state["final_report"] = synthesis_result.get("report", "")
            current_state["end_time"] = time.time()
            
            return current_state
            
        except Exception as e:
            self.logger.error(f"Error in _run_sync: {str(e)}")
            return {"error": str(e), "final_report": f"审查失败: {str(e)}"}

    def _preprocess_sync(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """同步预处理"""
        self.logger.info(f"Starting preprocessing for PR #{state_dict['pr_number']}")
        state_dict["start_time"] = time.time()

        # 检查diff内容是否为空
        diff = state_dict.get("diff", "")
        if not diff or diff.strip() == "":
            self.logger.error("Empty diff content detected")
            state_dict["error"] = "代码差异内容为空，无法进行分析"
            return state_dict
        
        # 检查diff格式是否有效
        if not self._is_valid_diff(diff):
            self.logger.error("Invalid diff format detected")
            state_dict["error"] = "代码差异格式不正确，请检查PR内容"
            return state_dict

        return state_dict

    def _static_analysis_sync(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """同步静态分析"""
        # 检查预处理是否有错误
        if state_dict.get("error"):
            self.logger.warning(f"Skipping static analysis due to preprocessing error: {state_dict['error']}")
            return {
                "findings": [],
                "error": f"预处理失败: {state_dict['error']}"
            }

        try:
            context = {
                "diff": state_dict["diff"],
                "pr_title": state_dict["pr_title"],
                "pr_description": state_dict["pr_description"],
                "file_path": state_dict["files"][0].get("filename") if state_dict["files"] else "unknown",
                "language": "python",
            }

            # 使用线程池运行异步函数
            import concurrent.futures
            
            def run_async():
                # 创建新的事件循环
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(self.static_analyst.analyze(context))
                finally:
                    new_loop.close()

            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_async)
                result = future.result(timeout=60)  # 60秒超时
            return result

        except Exception as e:
            self.logger.error(f"Error in static analysis: {str(e)}")
            return {"findings": [], "error": str(e)}

    def _security_analysis_sync(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """同步安全分析"""
        # 检查预处理是否有错误
        if state_dict.get("error"):
            self.logger.warning(f"Skipping security analysis due to preprocessing error: {state_dict['error']}")
            return {
                "findings": [],
                "error": f"预处理失败: {state_dict['error']}"
            }

        try:
            context = {
                "diff": state_dict["diff"],
                "pr_title": state_dict["pr_title"],
                "pr_description": state_dict["pr_description"],
                "file_path": state_dict["files"][0].get("filename") if state_dict["files"] else "unknown",
                "language": "python",
            }

            # 使用线程池运行异步函数
            import concurrent.futures
            
            def run_async():
                # 创建新的事件循环
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(self.security_expert.analyze(context))
                finally:
                    new_loop.close()

            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_async)
                result = future.result(timeout=60)  # 60秒超时
            return result

        except Exception as e:
            self.logger.error(f"Error in security analysis: {str(e)}")
            return {"findings": [], "error": str(e)}

    def _logic_review_sync(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """同步逻辑审查"""
        # 检查预处理是否有错误
        if state_dict.get("error"):
            self.logger.warning(f"Skipping logic review due to preprocessing error: {state_dict['error']}")
            return {
                "findings": [],
                "error": f"预处理失败: {state_dict['error']}"
            }

        try:
            previous_findings = []
            if state_dict.get("static_analysis_result"):
                previous_findings.extend(state_dict["static_analysis_result"].get("findings", []))

            context = {
                "diff": state_dict["diff"],
                "pr_title": state_dict["pr_title"],
                "pr_description": state_dict["pr_description"],
                "file_path": state_dict["files"][0].get("filename") if state_dict["files"] else "unknown",
                "language": "python",
                "previous_findings": previous_findings,
            }

            # 使用线程池运行异步函数
            import concurrent.futures
            
            def run_async():
                # 创建新的事件循环
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(self.logic_reviewer.analyze(context))
                finally:
                    new_loop.close()

            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_async)
                result = future.result(timeout=60)  # 60秒超时
            return result

        except Exception as e:
            self.logger.error(f"Error in logic review: {str(e)}")
            return {"findings": [], "error": str(e)}

    def _synthesize_sync(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """同步汇总"""
        try:
            self.logger.info("Synthesizing results...")

            agent_results = []
            if state_dict.get("static_analysis_result"):
                agent_results.append(state_dict["static_analysis_result"])
                self.logger.info(f"Added static analysis result: {state_dict['static_analysis_result'].get('status', 'unknown')}")
            if state_dict.get("security_analysis_result"):
                agent_results.append(state_dict["security_analysis_result"])
                self.logger.info(f"Added security analysis result: {state_dict['security_analysis_result'].get('status', 'unknown')}")
            if state_dict.get("logic_review_result"):
                agent_results.append(state_dict["logic_review_result"])
                self.logger.info(f"Added logic review result: {state_dict['logic_review_result'].get('status', 'unknown')}")

            self.logger.info(f"Total agent results to synthesize: {len(agent_results)}")

            # 使用线程池运行异步函数
            import concurrent.futures
            
            def run_async():
                # 创建新的事件循环
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    result = new_loop.run_until_complete(self.synthesizer.synthesize(agent_results))
                    self.logger.info(f"Synthesis result: {result}")
                    return result
                finally:
                    new_loop.close()

            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_async)
                result = future.result(timeout=60)  # 60秒超时
            
            return result

        except Exception as e:
            self.logger.error(f"Error in synthesis: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    def _is_valid_diff(self, diff: str) -> bool:
        """检查diff格式是否有效"""
        if not diff or diff.strip() == "":
            self.logger.error("Diff is empty or whitespace only")
            return False
            
        # 添加调试信息：显示diff的前几行
        diff_lines = diff.split('\n')
        self.logger.info(f"Diff content (first 10 lines): {diff_lines[:10]}")
        
        # 检查是否包含基本的diff结构
        has_diff_markers = any(
            line.startswith(('diff --git', '---', '+++', '@@', '+', '-'))
            for line in diff_lines
        )
        
        # 记录找到的diff标记类型
        found_markers = []
        for line in diff_lines:
            if line.startswith('diff --git'):
                found_markers.append('diff --git')
            elif line.startswith('---'):
                found_markers.append('---')
            elif line.startswith('+++'):
                found_markers.append('+++')
            elif line.startswith('@@'):
                found_markers.append('@@')
            elif line.startswith('+') and not line.startswith('+++'):
                found_markers.append('+')
            elif line.startswith('-') and not line.startswith('---'):
                found_markers.append('-')
        
        self.logger.info(f"Found diff markers: {set(found_markers)}")
        
        # 检查是否有实际的代码变更（不仅仅是空行和注释）
        code_changes = 0
        for line in diff_lines:
            if line.startswith('+') and not line.startswith('+++'):
                # 排除添加的空行和注释
                stripped = line[1:].strip()
                if stripped and not stripped.startswith('#'):
                    code_changes += 1
            elif line.startswith('-') and not line.startswith('---'):
                # 排除删除的空行和注释
                stripped = line[1:].strip()
                if stripped and not stripped.startswith('#'):
                    code_changes += 1
        
        # 严格验证：必须有diff标记或者有实际的代码变更
        is_valid = has_diff_markers or code_changes > 0
        
        # 如果没有有效的diff格式，显示GitHub集成功能即将推出的提示
        if not is_valid:
            self.logger.warning("GitHub集成功能即将推出！无效的diff格式或没有实际的代码变更。")
            return False
        
        # 如果有diff标记符但没有代码变更，记录警告而不是完全拒绝
        if has_diff_markers and code_changes == 0:
            self.logger.warning("Diff markers found but no code changes detected - possibly binary files or renames")
        
        # 如果没有diff标记符但有内容，记录信息
        if not has_diff_markers and len(diff_lines) > 0:
            self.logger.info("No standard diff markers found, but content provided - treating as valid diff")
        
        self.logger.info(f"Diff validation: has_diff_markers={has_diff_markers}, code_changes={code_changes}, is_valid={is_valid}, total_lines={len(diff_lines)}")
        return is_valid
