import asyncio
import json

from botocore.exceptions import ClientError
from fastapi import HTTPException

from src.config.env_settings import settings
from src.services.clients import S3Storage


async def validate_site_id(site_id: int) -> int:
    """Проверяет существование сайта."""
    site_ids = await get_site_ids()

    if site_id not in site_ids:
        raise HTTPException(
            status_code=404,
            detail="Site not found",
        )

    return site_id


async def get_next_site_id() -> int:
    """Возвращает следующий ID сайта."""
    if settings.mock_mode:
        return 1

    site_ids = await get_site_ids()
    return max(site_ids, default=0) + 1


async def get_site_ids() -> list[int]:
    """Возвращает список ID сайтов из реестра."""
    if settings.mock_mode:
        return [1]

    if settings.save_mode:
        try:
            raw = await asyncio.to_thread(
                settings.site_registry_path.read_bytes,
            )
        except FileNotFoundError:
            return []
    else:
        s3_settings = settings.s3_settings
        client = S3Storage.get_initialized_instance()

        try:
            response = await client.get_object(  # type: ignore
                Bucket=s3_settings.bucket_name,
                Key=settings.site_registry_key,
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")

            if error_code in {"NoSuchKey", "404"}:
                return []

            raise

        raw = await response["Body"].read()

    registry = json.loads(raw)
    return sorted(registry["site_ids"])


async def save_site_ids(site_ids: list[int]) -> None:
    """Сохраняет список ID сайтов в реестр."""
    if settings.mock_mode:
        return

    body = json.dumps(
        {"site_ids": sorted(set(site_ids))},
    ).encode("utf-8")

    if settings.save_mode:
        path = settings.site_registry_path
        path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, body)
    else:
        s3_settings = settings.s3_settings
        client = S3Storage.get_initialized_instance()

        await client.put_object(  # type: ignore
            Bucket=s3_settings.bucket_name,
            Key=settings.site_registry_key,
            Body=body,
            ContentType="application/json",
        )
