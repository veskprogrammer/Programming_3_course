# Лабораторная работа №3. Protocol Buffers и gRPC

### Киселев Георгий Петрович

### Группа: ИВТ-1.1

---

## 1. Постановка задачи

Выполнить практику по Protocol Buffers и gRPC, запустить сервис рекомендаций книг
и веб-приложение Marketplace локально и в Docker Compose. Исходный материал -
[ноутбук «Protocol Buffers и gRPC на практике»](https://drive.google.com/file/d/1Jm3R78LdC6KRbwZVnBy9fzYP8_r6RchC/view?usp=sharing).

---

## 2. Подготовка окружения

Команды рассчитаны на Python 3.12 и терминал macOS или Linux. Встроенный
Python 3.9 в macOS можно оставить как есть. Если Python 3.12 запускается
командой `python3.12`, используй её при создании окружения.

```bash
git clone https://github.com/veskprogrammer/Programming_3_course.git
cd Programming_3_course/Lab_3
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python generate.py
```

Команда `python generate.py` вызывает `python -m grpc_tools.protoc` для каждой
группы контрактов. Флаг `--python_out` создаёт классы Protobuf,
`--grpc_python_out` - заглушки клиента и базовые классы сервера, а
`--pyi_out` - аннотации типов. Сгенерированные файлы исключены из Git.

| В ноутбуке | В терминале |
|---|---|
| `%pip install` | `python -m pip install -r requirements.txt` в отдельном окружении |
| `%%writefile` | Исходники и контракты лежат в репозитории |
| `!{sys.executable} -m grpc_tools.protoc ...` | `python generate.py` |
| Серверы запускаются из ячеек | Отдельный терминал для каждого сервера или запуск проверок через `python check_deployment.py` |
| `await` на уровне ячейки | `asyncio.run(...)` в клиенте LibraryService |

---

## 3. Эксперименты с Protobuf и gRPC

| Часть практики | Что запускается и что наблюдаем |
|---|---|
| Сериализация | [protobuf_demo.py](protobuf_demo.py) создаёт `Book`, проверяет равенство исходного и восстановленного объекта, сравнивает размер и время обработки каталога из 1000 книг. Также показывает значение по умолчанию, `optional`, `oneof` и проверку типов |
| Двоичный формат | Тот же скрипт разбирает номера и типы полей, выводит varint, кодирование ZigZag и упакованный список |
| Эволюция схемы | Контракты [v1](protos/evolution/v1/user.proto) и [v2](protos/evolution/v2/user.proto) показывают сохранение неизвестного поля `email` при пересылке через старый код. Эксперимент с заменой типа `name` показывает, как поле может получить значение по умолчанию при разборе |
| Greeter | [Начальная версия](greeter_initial/) отвечает на `SayHello` и `SayHelloAgain`. [Расширенный контракт](protos/helloworld.proto) добавляет `SayMyName`. [Ошибочный клиент](wrong_type_client.py) показывает, почему два разных сообщения с одинаковыми номерами и типами полей могут успешно пройти через gRPC |
| Stats | [Клиент](stats_client.py) проверяет серверный поток `Countdown`, клиентский `Sum`, двунаправленный `RunningAverage`, отмену вызова и `INVALID_ARGUMENT` |
| LibraryService | [Клиент](library_client.py) получает книгу с метаданными, фильтрует поток по жанру, проверяет коды `NOT_FOUND`, `INVALID_ARGUMENT`, `UNAUTHENTICATED` и `DEADLINE_EXCEEDED`, затем параллельно запрашивает книги через `grpc.aio` |

Чтобы повторить все эксперименты и HTTP-проверки одной командой, из `Lab_3`:

```bash
python check_deployment.py
```

Скрипт последовательно запускает и останавливает серверы. Для ручной проверки
можно запускать пары `greeter_server.py` и `greeter_client.py` (порт 50051),
`stats_server.py` и `stats_client.py` (50053), `library_server.py` и
`library_client.py` (50052) в отдельных терминалах с активированным окружением.

Для LibraryService включён reflection. Если установлен `grpcurl`, список методов
доступен при работающем библиотечном сервере:

```bash
grpcurl -plaintext 127.0.0.1:50052 list library.v1.LibraryService
```

---

## 4. Локальное развёртывание Marketplace и Recommendations

Marketplace принимает HTTP-запрос, вызывает Recommendations по gRPC и
возвращает результат в JSON или HTML. Контракт обоих компонентов хранится в
[recommendations.proto](microservices/protos/recommendations.proto). Сервис выбирает
книги из каталога заданного жанра и ограничивает количество доступными
позициями. Порядок и состав подборки могут меняться между запросами.

Терминал 1, из `Lab_3`:

```bash
source .venv/bin/activate
cd microservices/recommendations
python recommendations.py
```

Терминал 2, из `Lab_3`:

```bash
source .venv/bin/activate
cd microservices/marketplace
python -m uvicorn marketplace:app --host 127.0.0.1 --port 8000
```

| Адрес | Результат |
|---|---|
| [127.0.0.1:8000/](http://127.0.0.1:8000/) | HTML-страница с тремя рекомендациями |
| [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Интерактивная документация FastAPI |
| `/api/v1/recommendations` | JSON с книгами, выбранными Recommendations |

```bash
curl -i 'http://127.0.0.1:8000/api/v1/recommendations?user_id=1&category=science_fiction&max_results=2'
curl -i 'http://127.0.0.1:8000/api/v1/recommendations?user_id=1&max_results=50'
```

Первый запрос должен вернуть `200 OK` и массив из двух объектов с полями `id`
и `title`. Во втором запросе `max_results` выходит за диапазон от 1 до 10,
поэтому FastAPI возвращает `422 Unprocessable Entity`. Если остановить
Recommendations через Ctrl+C и повторить первый запрос, Marketplace вернёт
`503 Service Unavailable` с телом `{"detail":"Recommendations service is unavailable"}`.

Для проверки с запущенными сервисами из `Lab_3`:

```bash
python -m pytest -q microservices/recommendations microservices/marketplace
```

Пять тестов проверяют количество рекомендаций, ограничение по размеру каталога
и коды ошибок gRPC. Два HTTP-теста проверяют HTML-страницу и JSON-ответ.

---

## 5. Развёртывание через Docker Compose

Команды выполняются из `Lab_3/microservices`. Нужны Docker и плагин Compose.

```bash
docker compose up --build -d --wait --wait-timeout 60
docker compose ps
curl -i 'http://127.0.0.1:8000/api/v1/recommendations?user_id=1&category=science_fiction&max_results=2'
docker compose stop recommendations
curl -i 'http://127.0.0.1:8000/api/v1/recommendations?user_id=1'
docker compose logs --no-color
docker compose down
```

Оба образа генерируют Python-модули из одного контракта при сборке.
В сети Compose Marketplace обращается к `recommendations:50051`. На компьютере
опубликован только порт Marketplace, привязанный к `127.0.0.1:8000`.
Compose ждёт готовности gRPC-порта перед запуском Marketplace. Параметр
`--wait` также ждёт успешного HTTP-запроса к главной странице.

---

## 6. Результаты проверки

На macOS и Ubuntu в GitHub Actions `python check_deployment.py` запустил сервисы
на петлевом интерфейсе. На каждой системе прошли пять тестов Recommendations
и два теста Marketplace. В логе Ubuntu зафиксированы следующие ответы:

```text
GET /api/v1/recommendations: 200 [{'id': 5, 'title': "The Hitchhiker's Guide to the Galaxy"}, {'id': 6, 'title': "Ender's Game"}]
GET /api/v1/recommendations (max_results=50): 422
GET /api/v1/recommendations после остановки gRPC: 503 {'detail': 'Recommendations service is unavailable'}
```

В том же запуске каталог из 1000 книг занял 49 566 байт в Protobuf и 152 597
байт в JSON. В этих данных JSON оказался в 3,1 раза больше.

[Журнал запуска на Ubuntu](https://github.com/veskprogrammer/Programming_3_course/actions/runs/47535840772/job/145722916980).
Локальный сценарий на macOS и Linux и развёртывание в Docker Compose проверяются в
[GitHub Actions](https://github.com/veskprogrammer/Programming_3_course/actions/workflows/lab3-grpc.yml).

---

## 7. Выводы

По контрактам `.proto` можно сгенерировать классы сообщений и интерфейсы RPC.
В примерах видно, как номера и типы полей влияют на совместимость, как gRPC
передаёт потоки, метаданные и ошибки, и как FastAPI использует gRPC-сервис
для выдачи рекомендаций по HTTP.
