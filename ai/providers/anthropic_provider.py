# -*- coding: utf-8 -*-
"""
Anthropic 服务商适配器

通过 Anthropic Messages API 与 Claude 系列模型通信。
支持普通文本生成和流式文本生成两种模式。

典型用途：
- Claude 系列模型的歌词创作
- Claude 系列模型的简谱文字生成

注意：Anthropic API 的消息格式与 OpenAI 略有不同：
- 系统提示词通过独立的 system 参数传递（而非作为消息角色）
- max_tokens 是必填参数
- 响应格式也有所不同
"""

import logging
from typing import Any, AsyncGenerator

import httpx

# 配置日志记录器
logger = logging.getLogger(__name__)


class AnthropicProvider:
    """
    Anthropic 服务商适配器

    通过 httpx 异步客户端直接调用 Anthropic Messages API，
    无需依赖 anthropic 官方 SDK。

    属性:
        api_key: Anthropic API 密钥
        base_url: API 基础地址
        model: 使用的模型名称
        timeout: 请求超时时间（秒）
    """

    # Anthropic 官方 API 基础地址
    DEFAULT_BASE_URL = "https://api.anthropic.com"
    # 默认模型
    DEFAULT_MODEL = "claude-sonnet-4-20250514"
    # 默认请求超时时间（秒）
    DEFAULT_TIMEOUT = 120.0
    # Anthropic API 版本
    API_VERSION = "2023-06-01"
    # 默认最大 token 数（Anthropic 要求必须指定）
    DEFAULT_MAX_TOKENS = 4096

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        """
        初始化 Anthropic 适配器

        参数:
            api_key: Anthropic API 密钥，必须提供
            base_url: API 基础地址，留空则使用官方地址
            model: 模型名称，留空则使用默认模型
            timeout: 请求超时时间（秒），留空则使用默认值
        """
        if not api_key:
            raise ValueError("Anthropic API 密钥不能为空")

        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.model = model or self.DEFAULT_MODEL
        self.timeout = timeout or self.DEFAULT_TIMEOUT

    def _build_headers(self) -> dict[str, str]:
        """
        构建 Anthropic API 请求头

        Anthropic 使用 x-api-key 头进行认证（不同于 OpenAI 的 Bearer Token）。
        还需要指定 anthropic-version 头声明 API 版本。

        返回:
            请求头字典
        """
        return {
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
            "Content-Type": "application/json",
        }

    def _build_request_body(
        self,
        prompt: str,
        system_prompt: str | None = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        构建 Anthropic Messages API 请求体

        Anthropic 的消息格式特点：
        - system 提示词作为顶层参数传递，不放在 messages 数组中
        - messages 数组只包含 user 和 assistant 角色的消息
        - max_tokens 是必填字段

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            stream: 是否启用流式模式
            **kwargs: 额外参数

        返回:
            请求体字典
        """
        # 从 kwargs 中提取参数
        model = kwargs.get("model", self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", self.DEFAULT_MAX_TOKENS)

        # 构建基础请求体
        request_body: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream,
            "messages": [
                {"role": "user", "content": prompt},
            ],
        }

        # Anthropic 的 system 提示词是顶层参数
        if system_prompt:
            request_body["system"] = system_prompt

        return request_body

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> str:
        """
        普通文本生成（非流式）

        向 Anthropic Messages API 发送请求，等待完整响应后返回生成的文本。

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            **kwargs: 额外参数，支持 temperature、max_tokens、model

        返回:
            AI 生成的文本内容

        异常:
            httpx.HTTPStatusError: API 返回非 2xx 状态码时抛出
            httpx.TimeoutException: 请求超时时抛出
        """
        request_body = self._build_request_body(
            prompt, system_prompt, stream=False, **kwargs
        )

        logger.info(
            "Anthropic 生成请求 - 模型: %s, 温度: %s",
            request_body["model"],
            request_body["temperature"],
        )

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/v1/messages",
                headers=self._build_headers(),
                json=request_body,
            )
            response.raise_for_status()

            data = response.json()

            # Anthropic 响应格式：content 是一个数组，每个元素有 type 和 text 字段
            # 通常只有一个 text 类型的 content block
            content_blocks = data.get("content", [])
            text_parts: list[str] = []
            for block in content_blocks:
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))

            result = "".join(text_parts)

            # 记录 token 使用情况
            usage = data.get("usage", {})
            if usage:
                logger.info(
                    "Anthropic token 用量 - 输入: %s, 输出: %s",
                    usage.get("input_tokens", "未知"),
                    usage.get("output_tokens", "未知"),
                )

            return result

    async def stream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """
        流式文本生成

        向 Anthropic Messages API 发送流式请求，逐块返回生成的文本。

        Anthropic 的 SSE 事件类型：
        - message_start: 消息开始，包含元数据
        - content_block_start: 内容块开始
        - content_block_delta: 内容增量，包含实际文本
        - content_block_stop: 内容块结束
        - message_delta: 消息级别的增量更新（如 stop_reason）
        - message_stop: 消息结束
        - ping: 心跳事件

        参数:
            prompt: 用户输入的提示词
            system_prompt: 系统提示词，可选
            **kwargs: 额外参数

        生成:
            逐块返回 AI 生成的文本片段
        """
        import json as json_module

        request_body = self._build_request_body(
            prompt, system_prompt, stream=True, **kwargs
        )

        logger.info("Anthropic 流式生成请求 - 模型: %s", request_body["model"])

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/messages",
                headers=self._build_headers(),
                json=request_body,
            ) as response:
                response.raise_for_status()

                # 用于跟踪当前事件类型的变量
                current_event_type: str | None = None

                async for line in response.aiter_lines():
                    # SSE 格式解析
                    # event: 行指定事件类型
                    if line.startswith("event: "):
                        current_event_type = line[7:].strip()
                        continue

                    # data: 行包含事件数据
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:]

                    # 尝试解析 JSON
                    try:
                        chunk = json_module.loads(data_str)
                    except json_module.JSONDecodeError:
                        logger.warning("无法解析 Anthropic 流式数据: %s", data_str)
                        continue

                    # 只处理 content_block_delta 事件中的文本增量
                    event_type = chunk.get("type", current_event_type)

                    if event_type == "content_block_delta":
                        # delta 中包含实际的文本片段
                        delta = chunk.get("delta", {})
                        if delta.get("type") == "text_delta":
                            text = delta.get("text", "")
                            if text:
                                yield text

                    elif event_type == "message_stop":
                        logger.info("Anthropic 流式生成完成")
                        break

                    elif event_type == "error":
                        # 处理流式传输中的错误事件
                        error_info = chunk.get("error", {})
                        error_msg = error_info.get(
                            "message", "未知错误"
                        )
                        logger.error("Anthropic 流式错误: %s", error_msg)
                        raise RuntimeError(
                            f"Anthropic 流式生成错误: {error_msg}"
                        )
