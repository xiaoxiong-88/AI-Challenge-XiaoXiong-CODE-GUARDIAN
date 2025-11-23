import asyncio
from typing import Optional
from zhipuai import ZhipuAI
from config.settings import settings
from utils.logger import logger


class LLMService:
    """与ZhipuAI GLM-4.6模型交互"""

    def __init__(self):
        self.api_key = settings.ZHIPU_API_KEY
        self.model = settings.ZHIPU_MODEL
        self.temperature = settings.ZHIPU_TEMPERATURE
        self.max_tokens = settings.ZHIPU_MAX_TOKENS
        self.logger = logger

        # 初始化ZhipuAI
        self.client = ZhipuAI(api_key=self.api_key)
        
        # 错误恢复计数器
        self.error_count = 0
        self.max_retries = 3

    async def call(self, prompt: str, timeout: int = 30) -> str:
        """
        调用GLM-4.6模型

        Args:
            prompt: 输入提示词
            timeout: 超时时间（秒）

        Returns:
            模型响应文本
        """
        try:
            self.logger.debug(f"Calling {self.model} with prompt length: {len(prompt)}")
            self.logger.debug(f"Prompt preview (first 200 chars): {prompt[:200]}...")

            # 在线程池中运行阻塞的API调用
            loop = asyncio.get_event_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    self._sync_call,
                    prompt
                ),
                timeout=timeout
            )

            self.logger.debug(f"LLM response length: {len(response)}")
            self.logger.debug(f"LLM response preview (first 200 chars): {response[:200]}...")
            
            # 成功响应，重置错误计数器
            self.error_count = 0
            return response

        except asyncio.TimeoutError:
            self.logger.error(f"LLM call timeout after {timeout}s")
            self.error_count += 1
            return self._get_fallback_response("timeout")
            
        except Exception as e:
            self.logger.error(f"Error calling LLM: {str(e)}")
            self.error_count += 1
            return self._get_fallback_response(f"error: {str(e)}")

    def _sync_call(self, prompt: str) -> str:
        """同步调用LLM（用于在executor中运行）"""
        try:
            self.logger.debug(f"Making sync call to {self.model} with max_tokens={self.max_tokens}")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                top_p=0.7,
                max_tokens=self.max_tokens,
            )

            # 提取响应文本
            if response.choices and response.choices[0].message.content:
                content = response.choices[0].message.content
                self.logger.debug(f"LLM returned content of length: {len(content)}")
                return content

            self.logger.warning(f"Unexpected response format: {response}")
            self.logger.warning(f"Response choices: {response.choices if hasattr(response, 'choices') else 'No choices'}")
            return ""

        except Exception as e:
            self.logger.error(f"Error in sync LLM call: {str(e)}")
            self.logger.error(f"Error type: {type(e).__name__}")
            # 重新抛出异常，让上层处理
            raise

    def _get_fallback_response(self, error_type: str) -> str:
        """获取降级响应，确保系统不会完全失败"""
        if self.error_count >= self.max_retries:
            self.logger.error(f"Max retries ({self.max_retries}) reached for error_type: {error_type}")
            # 返回一个基本的JSON结构，让系统可以继续运行
            return '{"issues": [], "vulnerabilities": [], "summary": "服务暂时不可用，请稍后重试"}'
        
        self.logger.warning(f"Returning fallback response for error_type: {error_type}, attempt: {self.error_count}")
        
        # 根据错误类型返回不同的降级响应
        if "timeout" in error_type:
            return '{"issues": [], "vulnerabilities": [], "summary": "请求超时，请检查网络连接"}'
        elif "error" in error_type:
            return '{"issues": [], "vulnerabilities": [], "summary": "服务暂时不可用，请稍后重试"}'
        else:
            return '{"issues": [], "vulnerabilities": [], "summary": "系统遇到问题，正在努力修复"}'

    async def batch_call(self, prompts: list, parallel: bool = True) -> list:
        """
        批量调用LLM

        Args:
            prompts: 提示词列表
            parallel: 是否并行调用

        Returns:
            响应列表
        """
        if parallel:
            tasks = [self.call(prompt) for prompt in prompts]
            return await asyncio.gather(*tasks, return_exceptions=True)
        else:
            results = []
            for prompt in prompts:
                result = await self.call(prompt)
                results.append(result)
            return results
