# -*- coding: utf-8 -*-
"""
OpenAI 服务商适配器

通过 OpenAI 兼容的 Chat Completions API 与 OpenAI（以及任何兼容 OpenAI 接口的服务）通信。
支持普通文本生成和流式文本生成两种模式。

典型用途：
- GPT-4o / GPT-4o-mini 等模型的歌词生成
- GPT 系列模型的简谱文字生成
"""

import logging
from typing import Any, AsyncGenerator

import httpx

# 配置日志记录器
logger = logging.getLogger(__name__)


class OpenAIProvider:
    """
    OpenAI 服务商适配器

    通过 httpx 异步客户端直接调用 OpenAI Chat Completions API，
    不依赖 openai 官方 SDK，保持与其他 Provider 一致的轻量实现。

    属性:
        api_key: OpenAI API 密钥
        base_url: API 基础地址，默认为 OpenAI 官方地址，可替换为兼容服务
        model: 使用的模型名称，默认 gpt-4o-mini
        timeout: 请求超时时间（秒）
    """

    # OpenAI 官方 API 基础地址
    DEFAULT_BASE_URL = "https://api.openai.com/v1"
    # 默认模型
    DEFAULT_MODEL = "gpt-4o-mini"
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
        初始化 OpenAI 适配器

        参数:
            api_key: OpenAI API 密钥，必须提供
            base_url: API 基础地址，留空则使用 OpenAI 官方地址
            model: 模型名称，留空则使用默认模型 gpt-4o-mini
            timeout: 请求超时时间（秒），留空则使用默认值 120 秒
        """
        if not api_key:
            raise ValueError("OpenAI API 密钥不能为空")

        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.model = model or self.DEFAULT_MODEL
        self.timeout = timeout or self.DEFAULT_TIMEOUT

    def _build_headers(self) -> dict[str, str]:
        """
        构建 HTTP 请求头

        返回:
            包含认证信息和内容类型的请求头字典
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _build_messages(
        self, prompt: str, system_prompt: str | None = None
    ) -> list[dict[str, str]]:
        """
        构建 OpenAI Chat Completions API 所需的消息列表

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，用于设定 AI 的角色和行为

        返回:
            符合 OpenAI 消息格式的字典列表
        """
        messages: list[dict[str, str]] = []

        # 如果提供了系统提示词，则添加到消息列表的开头
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # 添加用户消息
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

        向 OpenAI Chat Completions API 发送请求，等待完整响应后返回生成的文本。

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            **kwargs: 额外参数，支持以下字段：
                - temperature (float): 生成温度，控制随机性，范围 0.0-2.0
                - max_tokens (int): 最大生成 token 数
                - model (str): 覆盖默认模型

        返回:
            AI 生成的文本内容

        异常:
            httpx.HTTPStatusError: API 返回非 2xx 状态码时抛出
            httpx.TimeoutException: 请求超时时抛出
        """
        # 从 kwargs 中提取可选参数，使用实例默认值作为后备
        model = kwargs.get("model", self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens")

        # 构建请求体
        request_body: dict[str, Any] = {
            "model": model,
            "messages": self._build_messages(prompt, system_prompt),
            "temperature": temperature,
            "stream": False,
        }

        # max_tokens 仅在明确指定时添加，避免发送 None 值
        if max_tokens is not None:
            request_body["max_tokens"] = max_tokens

        logger.info("OpenAI 生成请求 - 模型: %s, 温度: %s", model, temperature)

        # 使用 httpx 异步客户端发送 POST 请求
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._build_headers(),
                json=request_body,
            )
            # 检查 HTTP 状态码，非 2xx 时抛出异常
            response.raise_for_status()

            # 解析响应 JSON
            data = response.json()

            # 从 choices 数组中提取第一个选项的消息内容
            content = data["choices"][0]["message"]["content"]

            # 记录 token 使用情况（如果响应中包含）
            usage = data.get("usage", {})
            if usage:
                logger.info(
                    "OpenAI token 用量 - 输入: %s, 输出: %s, 总计: %s",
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

        向 OpenAI Chat Completions API 发送流式请求，逐块返回生成的文本。
        适用于需要实时显示生成过程的场景（如聊天界面）。

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            **kwargs: 额外参数，支持以下字段：
                - temperature (float): 生成温度
                - max_tokens (int): 最大生成 token 数
                - model (str): 覆盖默认模型

        生成:
            逐块返回 AI 生成的文本片段

        异常:
            httpx.HTTPStatusError: API 返回非 2xx 状态码时抛出
            httpx.TimeoutException: 请求超时时抛出
        """
        import json as json_module

        # 从 kwargs 中提取可选参数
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

        logger.info("OpenAI 流式生成请求 - 模型: %s", model)

        # 使用 httpx 异步流式请求
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._build_headers(),
                json=request_body,
            ) as response:
                # 检查状态码
                response.raise_for_status()

                # 逐行读取 SSE（Server-Sent Events）数据
                async for line in response.aiter_lines():
                    # SSE 格式：每行以 "data: " 开头
                    if not line.startswith("data: "):
                        continue

                    # 提取 data 部分
                    data_str = line[6:]  # 去掉 "data: " 前缀

                    # "[DONE]" 表示流式传输结束
                    if data_str.strip() == "[DONE]":
                        logger.info("OpenAI 流式生成完成")
                        break

                    # 解析 JSON 数据
                    try:
                        chunk = json_module.loads(data_str)
                    except json_module.JSONDecodeError:
                        logger.warning("无法解析流式数据块: %s", data_str)
                        continue

                    # 从 delta 中提取文本内容
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content")

                    # 如果有内容则产出
                    if content:
                        yield content
