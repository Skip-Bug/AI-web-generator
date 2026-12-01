# 🚀 FastAI — AI Web Generator

> Генератор веб-приложений на базе искусственного интеллекта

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
| `SAVE_MODE` |   `false`    | Куда сохранять HTML: `true` — локально в `output/index.html`, `false` — в S3-хранилище. При `false` блок `S3__*` обязателен.         |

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
