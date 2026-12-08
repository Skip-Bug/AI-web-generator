from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import aioboto3
import httpx
from aiobotocore.client import AioBaseClient
from aiobotocore.config import AioConfig
from gotenberg_api import ScreenshotHTMLRequest
from html_page_generator import AsyncDeepseekClient, AsyncUnsplashClient

from src.config.env_settings import (
    DeepSeekSettings,
    GotenbergSettings,
    S3Settings,
    ScreenshotFormat,
    UnsplashSettings,
)
from src.utils.s3 import ensure_public_bucket


@asynccontextmanager
async def build_unsplash_client(
    settings: UnsplashSettings,
) -> AsyncGenerator[AsyncUnsplashClient]:
    """Инициализирует unspash клиент"""
    kwargs = {}
    if settings.proxy:
        kwargs["proxy"] = str(settings.proxy)
    async with AsyncUnsplashClient.setup(
        settings.api_key.get_secret_value(),
        timeout=settings.timeout,
        limits=httpx.Limits(max_connections=settings.max_connections),
        **kwargs,
    ):
        yield AsyncUnsplashClient.get_initialized_instance()


@asynccontextmanager
async def build_deepseek_client(
    settings: DeepSeekSettings,
) -> AsyncGenerator[AsyncDeepseekClient]:
    """Инициализирует deepseek клиент"""
    kwargs: dict[str, str] = {}
    if settings.base_url:
        kwargs["deepseek_base_url"] = str(settings.base_url)
    if settings.model:
        kwargs["deepseek_model"] = settings.model
    async with AsyncDeepseekClient.setup(
        settings.api_key.get_secret_value(),
        timeout=settings.timeout,
        limits=httpx.Limits(max_connections=settings.max_connections),
        **kwargs,
    ):
        yield AsyncDeepseekClient.get_initialized_instance()


class S3Storage:
    """Синглтон для работы с хранилищем S3."""

    _instance: AioBaseClient | None = None

    @classmethod
    @asynccontextmanager
    async def setup(cls, settings: S3Settings) -> AsyncGenerator[None]:
        """Инициализирует клиент S3 при старте приложения."""
        config = AioConfig(
            connect_timeout=settings.connect_timeout,
            read_timeout=settings.read_timeout,
            max_pool_connections=settings.max_pool_connections,
        )
        session = aioboto3.Session()

        async with session.client(
            "s3",
            endpoint_url=str(settings.endpoint_url),
            aws_access_key_id=settings.access_key_id.get_secret_value(),
            aws_secret_access_key=settings.secret_access_key.get_secret_value(),
            region_name=settings.region_name,
            config=config,
        ) as client:
            cls._instance = client

            try:
                await ensure_public_bucket(client, settings.bucket_name)
                yield
            finally:
                cls._instance = None

    @classmethod
    def get_initialized_instance(cls) -> AioBaseClient:
        """Возвращает клиент S3, если он уже инициализирован."""
        if cls._instance is None:
            raise RuntimeError("S3 клиент не инициализирован. Проверь lifespan.")
        return cls._instance


class GotenbergClient(httpx.AsyncClient):
    """Синглтон-клиент для Gotenberg."""

    _initialized_instance: "GotenbergClient | None" = None

    @classmethod
    @asynccontextmanager
    async def setup(cls, settings: GotenbergSettings) -> AsyncGenerator[None]:
        cls._initialized_instance = cls(
            base_url=str(settings.base_url),
            timeout=settings.timeout,
            limits=httpx.Limits(max_connections=settings.max_connections),
        )
        async with cls._initialized_instance:
            yield
        cls._initialized_instance = None

    @classmethod
    def get_initialized_instance(cls) -> "GotenbergClient":
        if client := cls._initialized_instance:
            return client
        raise RuntimeError("Клиент GotenbergClient не был проинициализирован. ")

    async def screenshot_html(
        self,
        index_html: str,
        width: int,
        image_format: ScreenshotFormat,
        wait_delay: float = 2.0,
    ) -> bytes:
        """Метод-обертка над ScreenshotHTMLRequest."""
        request = ScreenshotHTMLRequest(
            index_html=index_html,
            width=width,
            format=image_format,
            wait_delay=wait_delay,
        )
        return await request.asend(self)
