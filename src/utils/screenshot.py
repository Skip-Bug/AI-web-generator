"""Создание и сохранение скриншота сгенерированной страницы."""

import asyncio

from src.env_settings import settings
from src.services.clients import GotenbergClient, S3Storage

SCREENSHOT_KEY = "index.png"


async def generate_screenshot(html_content: str) -> bytes:
    """Возвращает байты скриншота (реального или заглушки)."""
    if settings.mock_mode:
        return await asyncio.to_thread(settings.screenshot_stub_path.read_bytes)

    gotenberg = GotenbergClient.get_initialized_instance()
    return await gotenberg.screenshot_html(
        index_html=html_content,
        width=settings.gotenberg.width,
        wait_delay=settings.gotenberg.wait_delay,
    )


async def save_screenshot(file_content: bytes) -> None:
    """Сохраняет скриншот: локально либо в S3 — по settings.save_mode."""
    if not file_content:
        return
    if settings.save_mode:
        await _save_screenshot_local(file_content)
    else:
        await _save_screenshot_s3(file_content)


async def take_screenshot(html_code: str) -> None:
    """Фоновая задача: Создаёт скриншот и сохраняет его локально или в S3."""
    print("[DEBUG] take_screenshot: старт")
    try:
        screenshot_bytes = await generate_screenshot(html_code)
        print(f"[DEBUG] take_screenshot: получено байт {len(screenshot_bytes)}")
        await save_screenshot(screenshot_bytes)
    except Exception as exc:
        print(f"[ERROR] Ошибка при создании/сохранении скриншота: {exc}")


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
        CacheControl="no-cache, no-store, must-revalidate",
    )
    print(f"[INFO] Скриншот сохранён в S3: {s3_settings.bucket_name}/{SCREENSHOT_KEY}")
