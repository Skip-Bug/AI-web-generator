import anyio
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from src.api.sites.schemas import (
    CreateSiteRequest,
    GeneratedSitesResponse,
    PatchSiteTitleRequest,
    SiteGenerationRequest,
    SiteResponse,
)
from src.config.env_settings import settings
from src.services.generation_stream import stream_generation
from src.services.site_cards import build_site, get_mock_site, load_site_card, save_site_card, update_site_title
from src.utils.site_id import get_next_site_id, get_site_ids, save_site_ids, validate_site_id

sites_router = APIRouter(tags=["Sites"], prefix="/sites")


@sites_router.get(
    "/my",
    summary="Список сайтов пользователя",
    response_description="Список всех сайтов, созданных текущим пользователем",
)
async def get_my_sites() -> GeneratedSitesResponse:
    if settings.mock_mode:
        card = await load_site_card(1)
        site = SiteResponse(**card) if card else get_mock_site()
        return GeneratedSitesResponse(sites=[site])

    site_ids = await get_site_ids()
    sites = []

    for site_id in site_ids:
        card = await load_site_card(site_id)

        if card is not None:
            sites.append(SiteResponse(**card))

    return GeneratedSitesResponse(sites=sites)


@sites_router.get(
    "/{site_id}",
    summary="Получение данных конкретного сайта",
    response_description="JSON-объект с полной информацией о сайте (метаданные)",
    response_model=SiteResponse,
)
async def get_site(site_id: int = Depends(validate_site_id)) -> SiteResponse:
    card = await load_site_card(site_id)
    return SiteResponse(**card) if card else get_mock_site()


@sites_router.post(
    "/create",
    summary="Создание карточки нового сайта",
    response_description="JSON-объект с данными только что созданного сайта",
    response_model=SiteResponse,
)
async def create_site(data: CreateSiteRequest) -> SiteResponse:
    if settings.mock_mode:
        site = get_mock_site().model_copy(
            update={"prompt": data.prompt},
        )

        if data.title is not None:
            site = site.model_copy(update={"title": data.title})
    else:
        site_id = await get_next_site_id()
        site = build_site(
            site_id=site_id,
            prompt=data.prompt,
            title=data.title,
        )
    with anyio.CancelScope(shield=True):
        await save_site_card(site.model_dump(mode="json"))

        if settings.mock_mode:
            return site

        site_ids = await get_site_ids()

        if site.id not in site_ids:
            await save_site_ids([*site_ids, site.id])

    return site


@sites_router.post(
    "/{site_id}/generate",
    response_class=StreamingResponse,
    summary="Генерация HTML кода сайта",
    description="Код сайта будет транслироваться стримом по мере генерации.",
    response_description="Непрерывный поток (стрим) с HTML-кодом",
    responses={
        200: {
            "description": "HTML-код сайта, передаётся стримом",
            "content": {
                "text/html": {
                    "schema": {
                        "type": "string",
                        "example": "<!DOCTYPE html><html><body>Стегозавры</body></html>",
                    },
                },
            },
        },
    },
)
async def generate_site(
    data: SiteGenerationRequest,
    site_id: int = Depends(validate_site_id),
) -> StreamingResponse:
    return StreamingResponse(
        stream_generation(site_id, data.prompt),
        media_type="text/html",
    )


@sites_router.patch(
    "/{site_id}",
    summary="Обновление названия карточки сайта",
    response_description="Обновлённая карточка сайта",
    response_model=SiteResponse,
)
async def patch_title(
    data: PatchSiteTitleRequest,
    site_id: int = Depends(validate_site_id),
) -> SiteResponse:
    site = await update_site_title(site_id, data.title)

    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")

    return site


@sites_router.delete(
    "/{site_id}",
    summary="Удаление сайта (TODO)",
)
async def delete_site(site_id: int) -> None:
    # TODO: реализовать удаление файлов сайта и обновление реестра.
    raise HTTPException(
        status_code=501,
        detail="Site deletion is not implemented",
    )
