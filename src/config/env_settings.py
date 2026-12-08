from pathlib import Path
from typing import Literal

from furl import furl
from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    PositiveFloat,
    PositiveInt,
    SecretStr,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class DeepSeekSettings(BaseModel):
    """Настройки доступа к модели DeepSeek для генерации HTML."""

    model_config = ConfigDict(extra="forbid")
    api_key: SecretStr
    max_connections: PositiveInt | None = None
    timeout: PositiveInt = 120
    base_url: AnyHttpUrl | None = None
    model: str | None = None


class UnsplashSettings(BaseModel):
    """Настройки клиента Unsplash для стоковых изображений."""

    model_config = ConfigDict(extra="forbid")
    api_key: SecretStr
    max_connections: PositiveInt | None = None
    timeout: PositiveInt = 20
    proxy: AnyHttpUrl | None = None


class S3Settings(BaseModel):
    """Настройки S3-совместимого хранилища сгенерированных сайтов."""

    model_config = ConfigDict(extra="forbid")
    endpoint_url: AnyHttpUrl
    access_key_id: SecretStr
    secret_access_key: SecretStr
    bucket_name: str
    region_name: str = "us-east-1"
    connect_timeout: PositiveInt = 5
    read_timeout: PositiveInt = 60
    max_pool_connections: PositiveInt = 10

    def get_object_url(self, key: str) -> str:
        """Возвращает публичную ссылку для просмотра объекта."""
        url_builder = furl(str(self.endpoint_url))
        url_builder.path.add(self.bucket_name)
        url_builder.path.add(key)
        return url_builder.url

    def get_download_url(self, key: str) -> str:
        """Возвращает публичную ссылку для скачивания HTML-файла."""
        url_builder = furl(self.get_object_url(key))
        url_builder.args["response-content-disposition"] = 'attachment; filename="index.html"'
        return url_builder.url


ScreenshotFormat = Literal["png", "jpeg", "webp"]


class GotenbergSettings(BaseModel):
    """Настройки клиента Gotenberg для генерации скриншотов."""

    model_config = ConfigDict(extra="forbid")
    base_url: AnyHttpUrl
    format: ScreenshotFormat = "png"
    width: PositiveInt = 1000
    timeout: PositiveInt = 30
    max_connections: PositiveInt = 10
    wait_delay: PositiveFloat = 5

    @property
    def extension(self) -> str:
        """Расширение файла для этого формата: jpeg → jpg."""
        return {"jpeg": "jpg"}.get(self.format, self.format)

    @property
    def content_type(self) -> str:
        return f"image/{self.format}"


class Settings(BaseSettings):
    """Основные настройки приложения, пути и режимы работы."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_nested_delimiter="__",
    )

    api_prefix: str = "/frontend-api"
    base_url: AnyHttpUrl = AnyHttpUrl("http://127.0.0.1:8000")

    debug: bool = False
    mock_mode: bool = False
    save_mode: bool = False

    stub_dir: Path = BASE_DIR / "stub"
    frontend_dir: Path = BASE_DIR / "frontend"
    output_dir: Path = BASE_DIR / "output"

    deepseek: DeepSeekSettings
    unsplash: UnsplashSettings
    s3: S3Settings | None = None
    gotenberg: GotenbergSettings

    @model_validator(mode="after")
    def validate_storage_settings(self):
        """Требует настройки S3, когда SAVE_MODE=false."""
        if not self.save_mode and self.s3 is None:
            raise ValueError("S3 settings are required when SAVE_MODE=false")
        return self

    @property
    def html_stub_path(self) -> Path:
        """Путь к файлу-заглушке для мок-режима."""
        return self.stub_dir / "Стегозавры_ Гиганты Юрского периода.html"

    @property
    def screenshot_stub_path(self) -> Path:
        """Путь к файлу-заглушке скриншота."""
        return self.stub_dir / "screenshot.jpg"

    @property
    def screenshot_filename(self) -> str:
        """Имя файла скриншота с расширением, соответствующим GOTENBERG__FORMAT."""
        return f"index.{self.gotenberg.extension}"

    @property
    def sites_dir(self) -> Path:
        """Директория для хранения сайтов."""
        return self.output_dir / "sites"

    @property
    def site_registry_path(self) -> Path:
        """Локальный путь к реестру сайтов."""
        return self.sites_dir / "index.json"

    @property
    def site_registry_key(self) -> str:
        """Ключ реестра сайтов в S3."""
        return "sites/index.json"

    @property
    def output_url(self) -> str:
        """URL директории с результатами генерации."""
        url_builder = furl(str(self.base_url))
        url_builder.path.add("output")
        return url_builder.url

    @property
    def s3_settings(self) -> S3Settings:
        """Возвращает настройки S3, если хранилище сконфигурировано."""
        if self.s3 is None:
            raise RuntimeError("S3 settings are not configured")
        return self.s3

    def get_site_file_path(self, site_id: int, filename: str) -> Path:
        """Возвращает локальный путь к файлу сайта."""
        return self.sites_dir / str(site_id) / filename

    def get_site_storage_key(self, site_id: int, filename: str) -> str:
        """Возвращает ключ файла сайта в S3."""
        return f"sites/{site_id}/{filename}"

    def get_site_file_url(self, site_id: int, filename: str) -> str:
        """Возвращает URL файла сайта в зависимости от режима хранения."""
        if not self.save_mode:
            storage_key = self.get_site_storage_key(site_id, filename)
            return self.s3_settings.get_object_url(storage_key)

        storage_key = furl(self.output_url)
        storage_key.path.add("sites")
        storage_key.path.add(str(site_id))
        storage_key.path.add(filename)
        return storage_key.url

    def get_site_download_url(self, site_id: int) -> str:
        """Возвращает ссылку для скачивания HTML-файла сайта."""
        if not self.save_mode:
            return self.s3_settings.get_download_url(
                self.get_site_storage_key(site_id, "index.html"),
            )

        return self.get_site_file_url(site_id, "index.html")


settings = Settings()  # type: ignore[reportCallIssue]
