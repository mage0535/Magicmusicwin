# -*- coding: utf-8 -*-
"""
Suno 音乐生成服务商适配器

通过 HTTP API 与 Suno 音乐生成服务通信，用于将文本描述转换为音乐文件。
当前实现为预留接口，支持自定义 Suno API 代理服务或未来官方 API。

典型用途：
- 根据歌词和风格描述生成音乐
- 根据编曲方案生成 WAV/MP3 音频文件

注意：
- Suno 目前没有公开的官方 API，本适配器假设通过第三方代理服务或自建代理调用
- 音乐生成通常是异步任务，需要轮询获取结果
- generate 和 stream_generate 方法在此适配器中的语义与 LLM 不同：
  - generate: 提交音乐生成任务并等待结果
  - stream_generate: 提交任务后逐步返回进度信息
"""

import asyncio
import logging
from typing import Any, AsyncGenerator

import httpx

# 配置日志记录器
logger = logging.getLogger(__name__)


class SunoProvider:
    """
    Suno 音乐生成服务商适配器

    支持通过 HTTP API 调用 Suno 或兼容的音乐生成服务。
    音乐生成是异步过程，本适配器封装了任务提交和结果轮询逻辑。

    属性:
        api_key: Suno API 密钥（或代理服务密钥）
        base_url: 音乐生成服务的基础地址
        timeout: HTTP 请求超时时间（秒）
        poll_interval: 轮询任务状态的间隔时间（秒）
        max_wait_time: 等待任务完成的最大时间（秒）
    """

    # 默认 API 基础地址（需要用户自行配置为实际的 Suno 代理服务地址）
    DEFAULT_BASE_URL = "http://localhost:3000"
    # 默认请求超时时间（秒）
    DEFAULT_TIMEOUT = 30.0
    # 默认轮询间隔（秒）
    DEFAULT_POLL_INTERVAL = 5.0
    # 默认最大等待时间（秒），音乐生成通常需要较长时间
    DEFAULT_MAX_WAIT_TIME = 600.0

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout: float | None = None,
        poll_interval: float | None = None,
        max_wait_time: float | None = None,
    ) -> None:
        """
        初始化 Suno 适配器

        参数:
            api_key: Suno API 密钥或代理服务认证密钥
            base_url: 音乐生成服务的基础地址，留空则使用本地默认地址
            timeout: 单次 HTTP 请求的超时时间（秒）
            poll_interval: 轮询任务状态的间隔时间（秒）
            max_wait_time: 等待任务完成的最大总时间（秒）
        """
        if not api_key:
            raise ValueError("Suno API 密钥不能为空")

        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout or self.DEFAULT_TIMEOUT
        self.poll_interval = poll_interval or self.DEFAULT_POLL_INTERVAL
        self.max_wait_time = max_wait_time or self.DEFAULT_MAX_WAIT_TIME

    def _build_headers(self) -> dict[str, str]:
        """
        构建 HTTP 请求头

        返回:
            请求头字典
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> str:
        """
        提交音乐生成任务并等待结果

        注意：此方法的返回值与 LLM Provider 不同。对于音乐生成服务，
        返回的是包含音频文件下载地址的 JSON 字符串。

        参数:
            prompt: 音乐描述文本（歌词 + 风格描述）
            system_prompt: 在此适配器中未使用，保留以符合统一接口
            **kwargs: 额外参数，支持以下字段：
                - duration (int): 音乐时长（秒），默认 120
                - style (str): 音乐风格标签
                - title (str): 歌曲标题
                - lyrics (str): 歌词文本（如果与 prompt 分开提供）
                - make_instrumental (bool): 是否生成纯器乐（无人声）

        返回:
            JSON 格式的字符串，包含生成结果信息（如音频下载 URL）

        异常:
            httpx.HTTPStatusError: API 返回错误状态码
            TimeoutError: 等待音乐生成超时
            RuntimeError: 音乐生成任务失败
        """
        import json as json_module

        # 构建音乐生成请求体
        request_body: dict[str, Any] = {
            "prompt": prompt,
            "make_instrumental": kwargs.get("make_instrumental", False),
        }

        # 添加可选参数
        if kwargs.get("title"):
            request_body["title"] = kwargs["title"]
        if kwargs.get("lyrics"):
            request_body["lyrics"] = kwargs["lyrics"]
        if kwargs.get("style"):
            request_body["tags"] = kwargs["style"]
        if kwargs.get("duration"):
            request_body["duration"] = kwargs["duration"]

        logger.info("Suno 音乐生成请求 - 风格: %s", kwargs.get("style", "未指定"))

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # 步骤1: 提交音乐生成任务
            submit_response = await client.post(
                f"{self.base_url}/api/generate",
                headers=self._build_headers(),
                json=request_body,
            )
            submit_response.raise_for_status()

            submit_data = submit_response.json()

            # 从提交响应中获取任务 ID 列表
            # Suno 通常一次生成两首歌曲
            task_ids: list[str] = []
            if isinstance(submit_data, list):
                # 响应是任务列表的情况
                task_ids = [item.get("id", "") for item in submit_data if item.get("id")]
            elif isinstance(submit_data, dict):
                # 响应是单个对象的情况
                task_id = submit_data.get("id") or submit_data.get("task_id", "")
                if task_id:
                    task_ids = [task_id]

            if not task_ids:
                raise RuntimeError("Suno 未返回有效的任务 ID")

            logger.info("Suno 任务已提交 - 任务ID: %s", task_ids)

            # 步骤2: 轮询等待任务完成
            result = await self._poll_task_status(client, task_ids)

            return json_module.dumps(result, ensure_ascii=False)

    async def _poll_task_status(
        self,
        client: httpx.AsyncClient,
        task_ids: list[str],
    ) -> dict[str, Any]:
        """
        轮询音乐生成任务的状态，直到完成或超时

        参数:
            client: httpx 异步客户端实例
            task_ids: 需要轮询的任务 ID 列表

        返回:
            包含所有已完成任务信息的字典

        异常:
            TimeoutError: 超过最大等待时间
            RuntimeError: 任务失败
        """
        elapsed_time = 0.0

        while elapsed_time < self.max_wait_time:
            # 查询任务状态
            # 使用逗号连接多个任务 ID
            ids_param = ",".join(task_ids)
            status_response = await client.get(
                f"{self.base_url}/api/get",
                headers=self._build_headers(),
                params={"ids": ids_param},
            )
            status_response.raise_for_status()

            status_data = status_response.json()

            # 检查所有任务是否完成
            tasks = status_data if isinstance(status_data, list) else [status_data]
            all_completed = True
            has_error = False

            for task in tasks:
                status = task.get("status", "")
                if status == "error":
                    has_error = True
                    error_msg = task.get("error_message", "未知错误")
                    logger.error("Suno 任务失败 - ID: %s, 错误: %s", task.get("id"), error_msg)
                elif status not in ("complete", "completed", "done"):
                    all_completed = False

            if has_error:
                raise RuntimeError("Suno 音乐生成任务失败，请检查日志")

            if all_completed:
                logger.info("Suno 所有任务已完成")
                # 提取结果信息
                results: dict[str, Any] = {
                    "status": "completed",
                    "songs": [],
                }
                for task in tasks:
                    song_info = {
                        "id": task.get("id", ""),
                        "title": task.get("title", ""),
                        "audio_url": task.get("audio_url", ""),
                        "duration": task.get("duration", 0),
                        "tags": task.get("tags", ""),
                    }
                    results["songs"].append(song_info)

                return results

            # 记录进度并等待下一次轮询
            logger.info(
                "Suno 任务进行中... 已等待 %.1f 秒 / 最大 %.1f 秒",
                elapsed_time,
                self.max_wait_time,
            )
            await asyncio.sleep(self.poll_interval)
            elapsed_time += self.poll_interval

        # 超时
        raise TimeoutError(
            f"Suno 音乐生成超时：已等待 {self.max_wait_time} 秒"
        )

    async def stream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """
        流式返回音乐生成进度

        与 LLM 的流式生成不同，此方法用于在音乐生成过程中
        逐步返回任务状态和进度信息，以便 UI 显示进度。

        参数:
            prompt: 音乐描述文本
            system_prompt: 未使用，保留以符合统一接口
            **kwargs: 额外参数，与 generate 方法相同

        生成:
            逐步返回 JSON 格式的进度信息字符串
        """
        import json as json_module

        # 构建请求体
        request_body: dict[str, Any] = {
            "prompt": prompt,
            "make_instrumental": kwargs.get("make_instrumental", False),
        }

        if kwargs.get("title"):
            request_body["title"] = kwargs["title"]
        if kwargs.get("lyrics"):
            request_body["lyrics"] = kwargs["lyrics"]
        if kwargs.get("style"):
            request_body["tags"] = kwargs["style"]
        if kwargs.get("duration"):
            request_body["duration"] = kwargs["duration"]

        logger.info("Suno 流式音乐生成请求")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # 提交任务
            submit_response = await client.post(
                f"{self.base_url}/api/generate",
                headers=self._build_headers(),
                json=request_body,
            )
            submit_response.raise_for_status()

            submit_data = submit_response.json()

            # 解析任务 ID
            task_ids: list[str] = []
            if isinstance(submit_data, list):
                task_ids = [item.get("id", "") for item in submit_data if item.get("id")]
            elif isinstance(submit_data, dict):
                task_id = submit_data.get("id") or submit_data.get("task_id", "")
                if task_id:
                    task_ids = [task_id]

            if not task_ids:
                yield json_module.dumps(
                    {"status": "error", "message": "未获取到任务 ID"},
                    ensure_ascii=False,
                )
                return

            # 返回任务提交成功的信息
            yield json_module.dumps(
                {
                    "status": "submitted",
                    "task_ids": task_ids,
                    "message": "音乐生成任务已提交",
                },
                ensure_ascii=False,
            )

            # 轮询并逐步返回进度
            elapsed_time = 0.0

            while elapsed_time < self.max_wait_time:
                await asyncio.sleep(self.poll_interval)
                elapsed_time += self.poll_interval

                # 查询状态
                ids_param = ",".join(task_ids)
                status_response = await client.get(
                    f"{self.base_url}/api/get",
                    headers=self._build_headers(),
                    params={"ids": ids_param},
                )
                status_response.raise_for_status()

                status_data = status_response.json()
                tasks = status_data if isinstance(status_data, list) else [status_data]

                all_completed = True
                has_error = False

                for task in tasks:
                    status = task.get("status", "")
                    if status == "error":
                        has_error = True
                    elif status not in ("complete", "completed", "done"):
                        all_completed = False

                if has_error:
                    yield json_module.dumps(
                        {"status": "error", "message": "音乐生成失败"},
                        ensure_ascii=False,
                    )
                    return

                if all_completed:
                    # 返回最终结果
                    songs = []
                    for task in tasks:
                        songs.append({
                            "id": task.get("id", ""),
                            "title": task.get("title", ""),
                            "audio_url": task.get("audio_url", ""),
                            "duration": task.get("duration", 0),
                        })

                    yield json_module.dumps(
                        {
                            "status": "completed",
                            "songs": songs,
                            "message": "音乐生成完成",
                        },
                        ensure_ascii=False,
                    )
                    return

                # 返回进度信息
                yield json_module.dumps(
                    {
                        "status": "processing",
                        "elapsed_seconds": elapsed_time,
                        "message": f"音乐生成中... 已等待 {elapsed_time:.0f} 秒",
                    },
                    ensure_ascii=False,
                )

            # 超时
            yield json_module.dumps(
                {
                    "status": "timeout",
                    "message": f"音乐生成超时（{self.max_wait_time} 秒）",
                },
                ensure_ascii=False,
            )

    async def generate_music(
        self,
        prompt: str,
        duration: int = 120,
        style: str = "",
        **kwargs: Any,
    ) -> bytes:
        """
        生成音乐并下载音频文件

        这是 MusicGenClient 调用的主要方法，提交生成任务、等待完成、
        然后下载音频文件并返回字节数据。

        参数:
            prompt: 音乐描述（可包含歌词和风格要求）
            duration: 期望的音乐时长（秒），默认 120 秒
            style: 音乐风格标签（如 "流行, 抒情, 钢琴"）
            **kwargs: 其他参数（title, lyrics, make_instrumental 等）

        返回:
            音频文件的字节数据

        异常:
            RuntimeError: 生成失败或无法下载音频
            TimeoutError: 超时
        """
        import json as json_module

        # 调用 generate 方法获取结果
        result_str = await self.generate(
            prompt=prompt,
            style=style,
            duration=duration,
            **kwargs,
        )

        result = json_module.loads(result_str)

        # 从结果中获取第一首歌曲的音频 URL
        songs = result.get("songs", [])
        if not songs:
            raise RuntimeError("Suno 未返回任何生成的音乐")

        audio_url = songs[0].get("audio_url", "")
        if not audio_url:
            raise RuntimeError("Suno 返回的结果中没有音频下载地址")

        logger.info("开始下载 Suno 音频文件: %s", audio_url)

        # 下载音频文件
        async with httpx.AsyncClient(timeout=300.0) as client:
            audio_response = await client.get(audio_url)
            audio_response.raise_for_status()

            audio_bytes = audio_response.content
            logger.info(
                "Suno 音频下载完成 - 大小: %.2f MB",
                len(audio_bytes) / (1024 * 1024),
            )

            return audio_bytes
