# Лабораторная работа №4. Сервис сокращения ссылок на FastAPI и Redis

### Киселев Георгий Петрович

### Группа: ИВТ-1.1

---

## 1. Постановка задачи

Разработать асинхронный HTTP-сервис, который сохраняет исходные адреса в
Redis, выдаёт короткие ссылки и перенаправляет по ним. Проверить валидацию
URL, повторное создание ссылки, обработку коллизий и запуск в Docker Compose.

[Методические указания](https://gist.github.com/nzhukov/d3ad560182a0719f07a89375a212670a) ·
[Вебинар «Redis python based cluster»](https://www.youtube.com/watch?v=VevV9Mr9oEA)

---

## 2. Реализация

| Файл | Назначение |
|---|---|
| `url_shortener/app.py` | Маршруты FastAPI, модели Pydantic и жизненный цикл приложения |
| `url_shortener/repository.py` | Вычисление кодов, разрешение коллизий и поиск ссылок |
| `url_shortener/redis_client.py` | Асинхронные операции `GET` и `SET NX` |
| `tests/test_links.py` | HTTP-проверки через TestClient с отдельным Redis |
| `Dockerfile`, `compose.yaml` | Сборка приложения и запуск стенда с Redis |
| `pyproject.toml`, `uv.lock` | Зависимости и зафиксированные версии для Python 3.11 |

FastAPI проверяет входной адрес с помощью `HttpUrl`. Репозиторий вычисляет
SHA-256 от нормализованного адреса в UTF-8 и берёт первые шесть
шестнадцатеричных символов. Redis атомарно резервирует ключ `link:{code}`
через `SET NX`. При повторном запросе сервис возвращает существующий
код. Если ключ занят другим адресом, репозиторий перебирает суффиксы
`-1`–`-31`. После 32 занятых вариантов API возвращает `503`.

Один клиент Redis создаётся на процесс в `lifespan` FastAPI, переиспользует
соединения и закрывается при остановке приложения. В Compose приложение
запускается после успешного `redis-cli ping`, а Redis хранит журнал AOF
в именованном томе.

---

## 3. Запуск

Команды выполняются из каталога `Lab_4`. Для запуска нужны Python 3.11,
`uv` и Docker с Compose.

```bash
git clone https://github.com/veskprogrammer/Programming_3_course.git
cd Programming_3_course/Lab_4
uv sync --locked
uv run --locked python --version
docker compose up --build -d --wait
```

Swagger UI откроется по адресу [http://localhost:8080/docs](http://localhost:8080/docs).
Для запуска приложения через Uvicorn можно отдельно поднять Redis и
использовать то же окружение.

```bash
docker run --rm -d --name shortener-redis -p 127.0.0.1:6379:6379 redis:7-alpine
uv run --locked uvicorn url_shortener.app:app --reload --port 8080
```

| Переменная | Локальное значение по умолчанию | Значение в Compose |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | `redis://redis:6379/0` |
| `BASE_URL` | `http://localhost:8080` | `http://localhost:8080` или значение из окружения |

---

## 4. Проверка API

```bash
curl -i -H 'Content-Type: application/json' \
  -d '{"url":"https://example.org/"}' http://localhost:8080/links
curl -i http://localhost:8080/links/8198d1
curl -i http://localhost:8080/8198d1
curl -i http://localhost:8080/links/missing
curl -i http://localhost:8080/missing
curl -i -H 'Content-Type: application/json' \
  -d '{"url":"example"}' http://localhost:8080/links
```

| Запрос | Результат |
|---|---|
| `POST /links` с корректным URL | `201`, поля `code` и `short_url` |
| `GET /links/8198d1` | `200`, поля `code` и `url` |
| `GET /8198d1` | `307`, заголовок `Location: https://example.org/` |
| Оба маршрута чтения с неизвестным кодом | `404` |
| `POST /links` без URL или с некорректным URL | `422` |

Чтобы проверить сохранность ссылки после перезапуска приложения, создай её
первой командой выше, затем выполни:

```bash
docker compose exec -T redis redis-cli GET link:8198d1
docker compose restart app
docker compose up -d --wait
curl -i http://localhost:8080/8198d1
```

### Коллизия

Сценарий использует отдельный экземпляр Compose с собственным томом и
портом Redis внутри сети Compose. Сперва останови основной стенд командой
`docker compose down`, чтобы освободить порт 8080.

```bash
docker compose -p lab4-collision up --build -d --wait
docker compose -p lab4-collision exec -T redis redis-cli SET link:8198d1 https://example.com/
curl -i -H 'Content-Type: application/json' \
  -d '{"url":"https://example.org/"}' http://localhost:8080/links
curl -i http://localhost:8080/links/8198d1-1
docker compose -p lab4-collision exec -T redis redis-cli MGET link:8198d1 link:8198d1-1
docker compose -p lab4-collision down --volumes
```

Первый ключ сохраняет `https://example.com/`, а новый код `8198d1-1`
ведёт на `https://example.org/`.

---

## 5. Автоматические проверки

Фикстура очищает базу 15 отдельного тестового экземпляра Redis перед каждым
тестом. Порт 6380 должен быть свободен перед запуском контейнера.

```bash
docker run --rm -d --name shortener-test-redis -p 127.0.0.1:6380:6379 redis:7-alpine
docker exec shortener-test-redis redis-cli PING
uv run --locked pytest -q
docker stop shortener-test-redis
```

Тесты проверяют создание и чтение, перенаправление, валидацию, неизвестные
коды, повторный запрос, коллизию и исчерпание вариантов. GitHub Actions
также запускает стенд Compose, проверяет Swagger, запись в Redis и
переход по ссылке после перезапуска приложения.

---

## 6. Результат

На Python 3.11.14 с отдельным Redis 7.4.2 прошли все 10 тестов.
Локальный запуск Uvicorn подтвердил доступность Swagger и OpenAPI,
создание и чтение ссылки, запись в Redis и ответ `307` после
перезапуска приложения с тем же экземпляром Redis.
