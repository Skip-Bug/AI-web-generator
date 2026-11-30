"""Создание и сохранение скриншота сгенерированной страницы."""

import asyncio

from src.env_settings import settings
from src.services.resources import S3Storage

SCREENSHOT_KEY = "index.png"


async def take_screenshot() -> bytes:
    """Возвращает байты скриншота страницы."""
    return await asyncio.to_thread(settings.screenshot_stub_path.read_bytes)


async def save_screenshot(file_content: bytes) -> None:
    """Сохраняет скриншот: локально либо в S3 — по settings.save_mode."""
    if not file_content:
        return
    if settings.save_mode:
        await _save_screenshot_local(file_content)
    else:
        await _save_screenshot_s3(file_content)


async def _save_screenshot_local(file_content: bytes) -> None:
    """Сохраняем скриншот локально."""
    output_path = settings.output_screenshot_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(output_path.write_bytes, file_content)
    print(f"[INFO] Скриншот сохранён локально: {output_path.absolute()}")


async def _save_screenshot_s3(file_content: bytes) -> None:
    """Сохраняем скриншот в хранилище S3."""
    s3_settings = settings.s3_settings
    s3_client = S3Storage.get_initialized_instance()

    await s3_client.put_object(  # type: ignore
        Bucket=s3_settings.bucket_name,
        Key=SCREENSHOT_KEY,
        Body=file_content,
        ContentType="image/png",
        ContentDisposition="inline",
    )
    print(f"[INFO] Скриншот сохранён в S3: {s3_settings.bucket_name}/{SCREENSHOT_KEY}")
