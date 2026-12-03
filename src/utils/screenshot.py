"""Создание и сохранение скриншота сгенерированной страницы."""

import asyncio

from anyio import CancelScope

from src.config.env_settings import settings
from src.config.logging_settings import logger
from src.services.clients import GotenbergClient, S3Storage


async def generate_screenshot(html_content: str) -> bytes:
    """Возвращает байты скриншота (реального или заглушки)."""
    if settings.mock_mode:
        return await asyncio.to_thread(settings.screenshot_stub_path.read_bytes)

    gotenberg = GotenbergClient.get_initialized_instance()
    return await gotenberg.screenshot_html(
        index_html=html_content,
        width=settings.gotenberg.width,
        image_format=settings.gotenberg.format,
        wait_delay=settings.gotenberg.wait_delay,
    )


async def save_screenshot(site_id: int, file_content: bytes) -> None:
    """Сохраняет скриншот: локально либо в S3 — по settings.save_mode."""
    if not file_content:
        return
    with CancelScope(shield=True):
        if settings.save_mode:
            await _save_screenshot_local(site_id, file_content)
        else:
            await _save_screenshot_s3(site_id, file_content)


async def take_screenshot(site_id: int, html_code: str) -> None:
    """Фоновая задача: Создаёт скриншот и сохраняет его локально или в S3."""
    logger.debug("Сайт %s: take_screenshot старт", site_id)
    try:
        screenshot_bytes = await generate_screenshot(html_code)
        logger.debug("Сайт %s: скриншот получен, байт %s", site_id, len(screenshot_bytes))
        await save_screenshot(site_id, screenshot_bytes)
    except Exception:
        logger.exception("Сайт %s: ошибка при создании/сохранении скриншота", site_id)


async def _save_screenshot_local(
    site_id: int,
    file_content: bytes,
) -> None:
    """Сохраняем скриншот локально."""
    output_path = settings.get_site_file_path(site_id, settings.screenshot_filename)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(output_path.write_bytes, file_content)
    logger.info("Сайт %s: скриншот сохранён локально: %s", site_id, output_path.absolute())


async def _save_screenshot_s3(site_id: int, file_content: bytes) -> None:
    """Сохраняем скриншот в хранилище S3."""
    s3_settings = settings.s3_settings
    s3_client = S3Storage.get_initialized_instance()

    screenshot_key = settings.get_site_storage_key(site_id, settings.screenshot_filename)

    await s3_client.put_object(  # type: ignore
        Bucket=s3_settings.bucket_name,
        Key=screenshot_key,
        Body=file_content,
        ContentType=settings.gotenberg.content_type,
        ContentDisposition="inline",
        CacheControl="no-cache, no-store, must-revalidate",
    )
    logger.info(
        "Сайт %s: скриншот сохранён в S3: %s/%s",
        site_id,
        s3_settings.bucket_name,
        screenshot_key,
    )
