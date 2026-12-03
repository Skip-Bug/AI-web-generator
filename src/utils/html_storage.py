"""Сохранение сгенерированного HTML: локально либо в S3."""

import asyncio

from anyio import CancelScope

from src.config.env_settings import settings
from src.config.logging_settings import logger
from src.services.clients import S3Storage


async def save_html(
    site_id: int,
    html_content: str,
) -> None:
    """Сохраняет готовый HTML: локально либо в S3 — по settings.save_mode."""
    if not html_content:
        return
    with CancelScope(shield=True):
        if settings.save_mode:
            await _save_local(site_id, html_content)
        else:
            # TODO: добавить резервное сохранение если нет соединения с хранилищем
            await _save_s3(site_id, html_content)


async def _save_local(
    site_id: int,
    html_content: str,
) -> None:
    """Сохраняем HTML локально."""
    output_path = settings.get_site_file_path(site_id, "index.html")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(
        output_path.write_text,
        html_content,
        encoding="utf-8",
    )
    logger.info("Сайт %s: HTML сохранён локально: %s", site_id, output_path.absolute())


async def _save_s3(site_id: int, html_content: str) -> None:
    """Сохраняем HTML в хранилище S3."""
    s3_settings = settings.s3_settings
    s3_client = S3Storage.get_initialized_instance()

    storage_key = settings.get_site_storage_key(site_id, "index.html")

    await s3_client.put_object(  # type: ignore
        Bucket=s3_settings.bucket_name,
        Key=storage_key,
        Body=html_content.encode("utf-8"),
        ContentType="text/html",
        ContentDisposition="inline",
    )
    logger.info(
        "Сайт %s: HTML сохранён в S3: %s/%s",
        site_id,
        s3_settings.bucket_name,
        storage_key,
    )
