# -*- coding: utf-8 -*-
"""
文字生成 LLM 客户端

统一的 LLM 调用接口，支持通过 OpenAI 兼容 API 调用各种大语言模型。
支持普通生成和流式生成两种模式。
"""

import logging
import os
from typing import AsyncGenerator, Optional

import httpx

# 禁用系统代理，避免 Windows 系统代理导致的 SSL/连接问题
os.environ.setdefault("NO_PROXY", "*")

logger = logging.getLogger(__name__)


class LLMClient:
    """
    LLM 文字生成客户端

    通过 OpenAI 兼容的 Chat Completions API 调用各种 LLM 服务。
    支持 OpenAI、Anthropic、DeepSeek 等服务商。
    """

    def __init__(
        self,
        api_key: str,
        api_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        timeout: float = 120.0,
    ):
        """
        初始化 LLM 客户端

        参数:
            api_key: API 密钥
            api_url: API 基础 URL（OpenAI 兼容接口）
            model: 模型名称
            timeout: 请求超时时间（秒）
        """
        self.api_key = api_key
        self.api_url = api_url.rstrip("/")
        self.model = model
        self.timeout = timeout

        # 创建异步 HTTP 客户端
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """
        生成文本响应

        参数:
            prompt: 用户提示词
            system_prompt: 系统提示词
            temperature: 生成温度（0-2），越高越随机
            max_tokens: 最大生成 token 数

        返回:
            生成的文本内容
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        try:
            response = await self._client.post(
                f"{self.api_url}/chat/completions",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

            content = data["choices"][0]["message"]["content"]
            logger.info("LLM 生成完成，模型: %s，字数: %d", self.model, len(content))
            return content

        except httpx.HTTPStatusError as e:
            logger.error("LLM API 请求失败: %s - %s", e.response.status_code, e.response.text)
            raise RuntimeError(f"LLM 调用失败: HTTP {e.response.status_code}") from e
        except Exception as e:
            logger.error("LLM 生成出错: %s", e)
            raise RuntimeError(f"LLM 生成出错: {e}") from e

    async def stream_generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """
        流式生成文本

        参数:
            prompt: 用户提示词
            system_prompt: 系统提示词
            temperature: 生成温度
            max_tokens: 最大 token 数

        生成:
            逐段返回的文本片段
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }

        try:
            async with self._client.stream(
                "POST",
                f"{self.api_url}/chat/completions",
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        import json
                        data = json.loads(data_str)
                        delta = data["choices"][0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content

        except Exception as e:
            logger.error("LLM 流式生成出错: %s", e)
            raise RuntimeError(f"流式生成出错: {e}") from e

    async def close(self):
        """关闭 HTTP 客户端"""
        await self._client.aclose()

    @staticmethod
    async def test_connection(
        api_key: str,
        api_url: str,
        model: str,
        timeout: float = 15.0,
    ) -> dict[str, any]:
        """
        测试 AI 服务商连接是否正常

        发送一个最简请求验证 API Key、URL 和模型是否可用。

        参数:
            api_key: API 密钥
            api_url: API 基础 URL
            model: 模型名称
            timeout: 超时时间（秒）

        返回:
            {"success": True/False, "message": "结果描述"}
        """
        api_url = api_url.rstrip("/")
        if not api_key:
            return {"success": False, "message": "API Key 不能为空"}
        if not api_url:
            return {"success": False, "message": "API URL 不能为空"}
        if not model:
            return {"success": False, "message": "模型名称不能为空"}

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        ) as client:
            try:
                response = await client.post(
                    f"{api_url}/chat/completions",
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": "请回复OK"}],
                        "max_tokens": 10,
                        "temperature": 0,
                    },
                )
                response.raise_for_status()
                data = response.json()

                # 验证响应格式
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if content:
                    return {"success": True, "message": f"连接成功！模型响应：{content.strip()[:50]}"}
                return {"success": True, "message": "连接成功！（响应为空但接口正常）"}

            except httpx.TimeoutException:
                return {"success": False, "message": "连接超时，请检查 API URL 是否正确或网络是否通畅"}
            except httpx.ConnectError:
                return {"success": False, "message": f"无法连接到 {api_url}，请检查 API URL 是否正确"}
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status == 401:
                    return {"success": False, "message": "API Key 认证失败，请检查 Key 是否正确"}
                elif status == 403:
                    return {"success": False, "message": "访问被拒绝，API Key 可能没有权限"}
                elif status == 404:
                    return {"success": False, "message": f"接口地址不存在，请检查 API URL（{api_url}/chat/completions）"}
                elif status == 429:
                    return {"success": False, "message": "请求频率超限，请稍后再试"}
                else:
                    body = e.response.text[:200]
                    return {"success": False, "message": f"HTTP {status} 错误：{body}"}
            except Exception as e:
                return {"success": False, "message": f"测试失败：{e}"}
