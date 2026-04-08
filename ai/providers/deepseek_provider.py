# -*- coding: utf-8 -*-
"""
DeepSeek 服务商适配器

DeepSeek 提供与 OpenAI 兼容的 Chat Completions API，因此本适配器的实现
与 OpenAI 适配器非常相似，主要区别在于：
- 默认 API 基础地址不同
- 默认模型名称不同
- 某些特有参数的支持（如 DeepSeek 的推理模式）

典型用途：
- DeepSeek-V3 / DeepSeek-Chat 模型的歌词生成
- DeepSeek 系列模型的简谱文字生成
- 性价比较高的中文文本生成方案
"""

import logging
from typing import Any, AsyncGenerator

import httpx

# 配置日志记录器
logger = logging.getLogger(__name__)


class DeepSeekProvider:
    """
    DeepSeek 服务商适配器

    由于 DeepSeek 提供 OpenAI 兼容接口，本适配器采用与 OpenAI 相同的
    请求/响应格式，仅调整默认配置值。

    属性:
        api_key: DeepSeek API 密钥
        base_url: API 基础地址
        model: 使用的模型名称
        timeout: 请求超时时间（秒）
    """

    # DeepSeek 官方 API 基础地址
    DEFAULT_BASE_URL = "https://api.deepseek.com/v1"
    # 默认模型
    DEFAULT_MODEL = "deepseek-chat"
    # 默认请求超时时间（秒）
    DEFAULT_TIMEOUT = 120.0

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        """
        初始化 DeepSeek 适配器

        参数:
            api_key: DeepSeek API 密钥，必须提供
            base_url: API 基础地址，留空则使用 DeepSeek 官方地址
            model: 模型名称，留空则使用默认模型 deepseek-chat
            timeout: 请求超时时间（秒），留空则使用默认值
        """
        if not api_key:
            raise ValueError("DeepSeek API 密钥不能为空")

        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.model = model or self.DEFAULT_MODEL
        self.timeout = timeout or self.DEFAULT_TIMEOUT

    def _build_headers(self) -> dict[str, str]:
        """
        构建 HTTP 请求头

        DeepSeek 使用与 OpenAI 相同的 Bearer Token 认证方式。

        返回:
            请求头字典
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _build_messages(
        self, prompt: str, system_prompt: str | None = None
    ) -> list[dict[str, str]]:
        """
        构建 Chat Completions 消息列表

        格式与 OpenAI 完全兼容。

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词

        返回:
            消息字典列表
        """
        messages: list[dict[str, str]] = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        return messages

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> str:
        """
        普通文本生成（非流式）

        通过 DeepSeek 的 OpenAI 兼容接口生成文本。

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            **kwargs: 额外参数，支持以下字段：
                - temperature (float): 生成温度，范围 0.0-2.0
                - max_tokens (int): 最大生成 token 数
                - model (str): 覆盖默认模型

        返回:
            AI 生成的文本内容

        异常:
            httpx.HTTPStatusError: API 返回非 2xx 状态码时抛出
            httpx.TimeoutException: 请求超时时抛出
        """
        model = kwargs.get("model", self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens")

        # 构建请求体（OpenAI 兼容格式）
        request_body: dict[str, Any] = {
            "model": model,
            "messages": self._build_messages(prompt, system_prompt),
            "temperature": temperature,
            "stream": False,
        }

        if max_tokens is not None:
            request_body["max_tokens"] = max_tokens

        logger.info("DeepSeek 生成请求 - 模型: %s, 温度: %s", model, temperature)

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._build_headers(),
                json=request_body,
            )
            response.raise_for_status()

            data = response.json()

            # 响应格式与 OpenAI 一致
            content = data["choices"][0]["message"]["content"]

            # 记录 token 使用量
            usage = data.get("usage", {})
            if usage:
                logger.info(
                    "DeepSeek token 用量 - 输入: %s, 输出: %s, 总计: %s",
                    usage.get("prompt_tokens", "未知"),
                    usage.get("completion_tokens", "未知"),
                    usage.get("total_tokens", "未知"),
                )

            return content

    async def stream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """
        流式文本生成

        通过 DeepSeek 的 OpenAI 兼容 SSE 接口逐块返回生成文本。

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            **kwargs: 额外参数

        生成:
            逐块返回 AI 生成的文本片段
        """
        import json as json_module

        model = kwargs.get("model", self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens")

        # 构建请求体，启用流式模式
        request_body: dict[str, Any] = {
            "model": model,
            "messages": self._build_messages(prompt, system_prompt),
            "temperature": temperature,
            "stream": True,
        }

        if max_tokens is not None:
            request_body["max_tokens"] = max_tokens

        logger.info("DeepSeek 流式生成请求 - 模型: %s", model)

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._build_headers(),
                json=request_body,
            ) as response:
                response.raise_for_status()

                # 逐行解析 SSE 数据（格式与 OpenAI 一致）
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:]

                    # 流式传输结束标记
                    if data_str.strip() == "[DONE]":
                        logger.info("DeepSeek 流式生成完成")
                        break

                    try:
                        chunk = json_module.loads(data_str)
                    except json_module.JSONDecodeError:
                        logger.warning("无法解析 DeepSeek 流式数据: %s", data_str)
                        continue

                    # 从 delta 中提取文本内容
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content")

                    if content:
                        yield content
