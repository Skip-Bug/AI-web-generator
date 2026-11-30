"""Сохранение сгенерированного HTML: локально либо в S3."""

import asyncio
from pathlib import Path

from anyio import CancelScope

from src.env_settings import settings
from src.services.resources import S3Storage

HTML_KEY = "index.html"


async def save_html(
    html_content: str,
    output_path: Path | None = None,
) -> None:
    """Сохраняет готовый HTML: локально либо в S3 — по settings.save_mode."""
    if not html_content:
        return
    with CancelScope(shield=True):
        if settings.save_mode:
            await _save_local(html_content, output_path)
        else:
            # TO DO: добавить резервное сохранение если нет соединения с хранилищем
            await _save_s3(html_content)


async def _save_local(
    html_content: str,
    output_path: Path | None = None,
) -> None:
    """Сохраняем HTML локально."""
    if output_path is None:
        output_path = settings.html_output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(
        output_path.write_text,
        html_content,
        encoding="utf-8",
    )
    print(f"[INFO] HTML сохранён локально: {output_path.absolute()}")


async def _save_s3(html_content: str) -> None:
    """Сохраняем HTML в хранилище S3."""
    s3_settings = settings.s3_settings
    s3_client = S3Storage.get_initialized_instance()

    await s3_client.put_object(  # type: ignore
        Bucket=s3_settings.bucket_name,
        Key=HTML_KEY,
        Body=html_content.encode("utf-8"),
        ContentType="text/html",
        ContentDisposition="inline",
    )
    print(f"[INFO] HTML сохранён в S3: {s3_settings.bucket_name}/{HTML_KEY}")
