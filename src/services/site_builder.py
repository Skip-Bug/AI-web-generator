import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path

from fastapi import HTTPException
from html_page_generator import AsyncPageGenerator

from src.config.env_settings import settings
from src.config.logging_settings import logger
from src.services.site_cards import update_site_title
from src.utils.background import run_in_background
from src.utils.html_storage import save_html
from src.utils.screenshot import take_screenshot


def is_html_complete(html_code: str | None) -> bool:
    """Эвристическая проверка, что HTML не обрезан."""
    return bool(html_code) and "</html>" in html_code


async def _stream_with_title(
    site_id: int,
    generator: AsyncPageGenerator,
    user_prompt: str,
) -> AsyncGenerator[str]:
    """Прокидывает чанки дальше и логирует заголовок, как только он появился."""
    title_logged = False
    async for chunk in generator(user_prompt):
        if not isinstance(chunk, str):
            continue

        if not title_logged and generator.html_page.title:
            logger.info("Сайт %s, заголовок: %s", site_id, generator.html_page.title)
            title_logged = True

        yield chunk


async def stream_stub_html(
    site_id: int,
    file_path: Path,
) -> AsyncGenerator[str]:
    """Читает HTML из файла и передаёт его частями."""
    html_content = await asyncio.to_thread(
        file_path.read_text,
        encoding="utf-8",
    )
    try:
        chunk_size = 100
        for i in range(0, len(html_content), chunk_size):
            chunk = html_content[i : i + chunk_size]
            yield chunk
            await asyncio.sleep(0.05)
    finally:
        try:
            await save_html(site_id, html_content)
            logger.debug("Сайт %s: запускаю фоновую задачу скриншота", site_id)
            run_in_background(take_screenshot(site_id, html_content))
        except Exception:
            logger.exception("Сайт %s: ошибка при сохранении HTML", site_id)


async def stream_page(
    site_id: int,
    user_prompt: str,
) -> AsyncGenerator[str]:
    """Стримит HTML и сохраняет итоговый результат генератора."""
    generator = AsyncPageGenerator(debug_mode=settings.debug)
    try:
        async for chunk in _stream_with_title(site_id, generator, user_prompt):
            yield chunk
    finally:
        html_code = generator.html_page.html_code
        if is_html_complete(html_code):
            await save_html(site_id, html_code)
            title = generator.html_page.title
            if title:
                await update_site_title(site_id, title)
                logger.info("Сайт %s: карточка обновлена — %s", site_id, title)
            logger.debug("Сайт %s: запускаю фоновую задачу скриншота", site_id)
            run_in_background(take_screenshot(site_id, html_code))
        else:
            logger.warning("Сайт %s: получен неполный HTML. Файл не сохранён.", site_id)


def get_html_stream(site_id: int, prompt: str) -> AsyncGenerator[str]:
    """Выбирает источник HTML в зависимости от режима работы."""
    if not settings.mock_mode:
        return stream_page(site_id, prompt)

    if not settings.html_stub_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Stub file not found",
        )

    return stream_stub_html(site_id, settings.html_stub_path)
