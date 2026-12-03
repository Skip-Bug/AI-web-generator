import asyncio
import json
from datetime import datetime

from botocore.exceptions import ClientError

from src.api.sites.schemas import SiteResponse
from src.config.env_settings import settings
from src.services.clients import S3Storage


def get_mock_site() -> SiteResponse:
    """Формирует карточку тестового сайта."""
    mock_date = datetime.fromisoformat("2025-06-15T18:29:56+00:00")

    return build_site(
        site_id=1,
        title="Стегозавры: Гиганты Юрского периода",
        prompt="Сделай сайт про Стегозавров",
        created_at=mock_date,
        updated_at=mock_date,
    )


def build_site(
    site_id: int,
    prompt: str,
    title: str | None = None,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
) -> SiteResponse:
    """Формирует карточку сайта."""
    now = datetime.now().astimezone()

    return SiteResponse(
        id=site_id,
        title=title or "",
        prompt=prompt,
        created_at=created_at if created_at is not None else now,
        updated_at=updated_at if updated_at is not None else now,
        html_code_url=settings.get_site_file_url(site_id, "index.html"),
        html_code_download_url=settings.get_site_file_url(
            site_id,
            "index.html",
            download=True,
        ),
        screenshot_url=settings.get_site_file_url(site_id, settings.screenshot_filename),
    )


async def save_site_card(card: dict) -> None:
    """Сохраняет карточку сайта."""
    site_id = card["id"]
    body = json.dumps(card, ensure_ascii=False).encode("utf-8")

    if settings.save_mode:
        path = settings.get_site_file_path(site_id, "site.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, body)
    else:
        s3_settings = settings.s3_settings
        client = S3Storage.get_initialized_instance()

        await client.put_object(  # type: ignore
            Bucket=s3_settings.bucket_name,
            Key=settings.get_site_storage_key(site_id, "site.json"),
            Body=body,
            ContentType="application/json",
        )


async def load_site_card(site_id: int) -> dict | None:
    """Загружает карточку сайта."""
    if settings.save_mode:
        path = settings.get_site_file_path(site_id, "site.json")

        try:
            raw = await asyncio.to_thread(path.read_bytes)
        except FileNotFoundError:
            return None
    else:
        s3_settings = settings.s3_settings
        client = S3Storage.get_initialized_instance()

        try:
            response = await client.get_object(  # type: ignore
                Bucket=s3_settings.bucket_name,
                Key=settings.get_site_storage_key(site_id, "site.json"),
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")

            if error_code in {"NoSuchKey", "404"}:
                return None

            raise

        raw = await response["Body"].read()

    return json.loads(raw)


async def update_site_title(
    site_id: int,
    title: str,
) -> SiteResponse | None:
    """Обновляет название карточки сайта."""
    card = await load_site_card(site_id)

    if card is None:
        return None

    card["title"] = title
    card["updated_at"] = datetime.now().astimezone().isoformat()

    await save_site_card(card)

    return SiteResponse(**card)
