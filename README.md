# 🚀 FastAI — AI Web Generator

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Pydantic-2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![uv](https://img.shields.io/badge/uv-package%20manager-DE5FA3?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
[![Ruff](https://img.shields.io/badge/Ruff-linter-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![pre-commit](https://img.shields.io/badge/pre--commit-hooks-D7FF64)](https://pre-commit.com/)
[![Ruff Lint](https://github.com/Skip-Bug/AI-web-generator/actions/workflows/ruff.yml/badge.svg)](https://github.com/Skip-Bug/AI-web-generator/actions/workflows/ruff.yml)

[![DeepSeek](https://img.shields.io/badge/DeepSeek-LLM-4D6BFE)](https://platform.deepseek.com/)
[![Unsplash](https://img.shields.io/badge/Unsplash-images-111111?logo=unsplash&logoColor=white)](https://unsplash.com/developers)
[![MinIO](https://img.shields.io/badge/MinIO-S3%20storage-C72E49?logo=minio&logoColor=white)](https://min.io/)
[![Gotenberg](https://img.shields.io/badge/Gotenberg-screenshots-2E7D32)](https://gotenberg.dev/)

---

FastAI — это веб-сервис на базе DeepSeek, который использует AI для создания и генерации интерактивных веб-страниц. Проект превращает текстовое описание в готовый сайт. Вы пишете промпт на естественном языке (например, «Сделай сайт про динозавров»), а система генерирует полноценную HTML-страницу с адаптивным дизайном, стилями и изображениями (через API Unsplash). Результат транслируется в реальном времени, сохраняется в S3 или локально, а также автоматически создаётся скриншот готовой страницы (с помощью Gotenberg).

---

## 📋 Требования

Для работы проекта необходимы **Python**, виртуальное окружение и пакетный менеджер **uv**.

| Компонент |  Минимальная версия  |
| :-------- | :------------------: |
| 🐍 Python |      **3.13+**       |
| 📦 uv     | последняя стабильная |

Проверьте установленную версию Python:

```bash
python --version
uv --version
```

## 🚀 Локальный запуск

```bash
git clone https://github.com/Skip-Bug/Ai-web-generator.git ai-web-generator
cd ai-web-generator
```

### Виртуальное окружение

Если uv не установлен — [установка](https://docs.astral.sh/uv/installation/).

```shell
uv sync                              # создаст .venv, установит Python и зависимости
source .venv/bin/activate            # Linux / macOS
.\.venv\Scripts\activate             # Windows
```

## ⚙️ Переменные окружения

> ⚠️ **Важно:** Файл `.env` содержит секретные данные (API-ключи) и **не должен** попадать в репозиторий. Он уже добавлен в `.gitignore`.

Создайте файл `.env` в корне проекта, скопировав шаблон:

```bash
cp example.env .env
```

**Полный список переменных с комментариями и ссылками, где получить ключи, — в файле [`example.env`](./example.env).**

> ⚠️ **По умолчанию** проект настроен на прод-режим: `SAVE_MODE=false`, `MOCK_MODE=false`. Для локальной разработки скопируйте `example.env` в `.env` и переключите флаги — см. ниже.

### Режимы работы

Три переключателя приложения между «боевым» и отладочными режимами.

| Переменная  | По умолчанию | Описание                                                                                                                             |
| :---------- | :----------: | :----------------------------------------------------------------------------------------------------------------------------------- |
| `DEBUG`     |   `false`    | Отладочный режим генератора HTML: подробный лог шагов сборки страницы и проброс исключений, которые в обычном режиме проглатываются. |
| `MOCK_MODE` |   `false`    | Мок-режим: реальный вызов DeepSeek не выполняется, вместо него отдаётся готовый файл из `stub/`.                                     |
| `SAVE_MODE` |   `false`    | Куда сохранять HTML: `true` — локально в `output/sites/{site_id}/`, `false` — в S3-хранилище. При `false` блок `S3__*` обязателен.   |

Подробнее о режимах и рекомендуемых конфигурациях — в [CONTRIBUTING.md](./CONTRIBUTING.md).

### DeepSeek (LLM)

Генерация HTML-кода по запросу пользователя.

**API-ключ:** [platform.deepseek.com](https://platform.deepseek.com/) → API Keys

**Параметры:** `DEEPSEEK__MAX_CONNECTIONS`, `DEEPSEEK__TIMEOUT`, `DEEPSEEK__BASE_URL`, `DEEPSEEK__MODEL` — в [`example.env`](./example.env).

### Unsplash (Изображения)

Поиск изображений для сгенерированного сайта.

**API-ключ:** [unsplash.com/oauth/applications](https://unsplash.com/oauth/applications) → создать приложение → скопировать токен

**Параметры:** `UNSPLASH__MAX_CONNECTIONS`, `UNSPLASH__TIMEOUT`, `UNSPLASH__PROXY` — в [`example.env`](./example.env).

### S3-хранилище

Сохранение сгенерированных HTML-файлов. Требуется при `SAVE_MODE=false`.

**Локально:** MinIO через Docker — инструкция в [CONTRIBUTING.md](./CONTRIBUTING.md#настройка-локального-s3-хранилища-minio)

**Параметры:** `S3__ENDPOINT_URL`, `S3__ACCESS_KEY_ID`, `S3__SECRET_ACCESS_KEY`, `S3__BUCKET_NAME` и другие — в [`example.env`](./example.env).

### Gotenberg (Скриншоты)

Генерация PNG-скриншотов сгенерированных HTML-страниц через демо-версию API.

**API-URL:** [demo.gotenberg.dev](https://demo.gotenberg.dev) — демо-версия, без локального запуска.

**Параметры:** `GOTENBERG__BASE_URL`, `GOTENBERG__WIDTH`, `GOTENBERG__TIMEOUT`, `GOTENBERG__WAIT_DELAY` и другие — в [`example.env`](./example.env).

## 🏃 Запуск

```shell
poe run
```

Проект запустится по адресу [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

> **Быстрый старт без ключей:** в `.env` выставите `DEBUG=true`, `MOCK_MODE=true`, `SAVE_MODE=true` — проект запустится без API-ключей и Docker.
