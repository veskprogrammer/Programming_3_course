# Лабораторная работа №2. Пакет OpenWeather и публикация в TestPyPI

### Киселев Георгий Петрович

### Группа: ИВТ-1.1

---

## 1. Постановка задачи

Изучить структуру Python-пакетов, подготовить клиент OpenWeather к установке
через `pip` и опубликовать дистрибутивы в TestPyPI. Указать в описании ссылку
на репозиторий с исходным кодом.

В репозитории [Programming_2_course](https://github.com/veskprogrammer/Programming_2_course)
исходный проект OpenWeather не найден. Для работы реализован новый клиент
по [документации OpenWeather](https://openweathermap.org/current).

---

## 2. Исследование пакетов

| Пакет | Что изучено | Что применено в работе |
|---|---|---|
| [requests](https://github.com/psf/requests/blob/main/pyproject.toml) | Метаданные сборки хранятся в `pyproject.toml`, импортируемый код - в `src/requests/`, тесты - в `tests/` | Та же структура каталогов и декларативные метаданные |
| [yandex-weather-api](https://pypi.org/project/yandex-weather-api/) | Тонкая обёртка над погодным API. Описание показывает подключение с ключом, а PyPI предоставляет wheel и sdist | Словари из ответа API, пример с ключом и два формата сборки |
| [python-open-weather](https://github.com/pmk456/python-open-weather) | Настройки setuptools вынесены в `setup.cfg`, класс `Weather` находится в `src/weather/`. Имя дистрибутива отличается от имени импорта | Имя дистрибутива `vesk-openweather`, имя импорта `vesk_openweather`. Для пользователя предусмотрен класс клиента |

При сборке использованы [инструкция Proglib](https://proglib.io/p/kak-opublikovat-svoyu-python-biblioteku-na-pypi-2020-01-28),
[рекомендации Хабра](https://habr.com/ru/articles/483512/) и
[руководство PyPA по TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/).

---

## 3. Реализация

1. `OpenWeatherClient` принимает API-ключ в аргументе или из переменной окружения
   `OPENWEATHER_API_KEY`. Ключ используется только при выполнении запроса.
2. При поиске по названию города клиент получает координаты через
   [Geocoding API](https://openweathermap.org/api/geocoding-api). Далее он вызывает
   [Current Weather API](https://openweathermap.org/current) или
   [Five Day Forecast API](https://openweathermap.org/forecast5). При вызове по
   координатам геокодирование пропускается.
3. Клиент возвращает словарь с данными OpenWeather. Некорректные параметры приводят
   к `ValueError`, ошибки API, сети и декодирования ответа - к `OpenWeatherError`.
4. Сборка формирует wheel и sdist. Описание пакета содержит пример импорта и
   ссылку на исходники. Поддерживаемые версии объявлены в `pyproject.toml`.
5. GitHub Actions проверяет стиль, сборку, метаданные и тесты. Матрица тестирования
   включает Python 3.9-3.14 на Linux, macOS и Windows. В CI выводится покрытие кода.

| Файл | Назначение |
|---|---|
| [client.py](src/vesk_openweather/client.py) | Клиент OpenWeather и обработка ошибок |
| [__init__.py](src/vesk_openweather/__init__.py) | Публичный импорт клиента и исключения |
| [pyproject.toml](pyproject.toml) | Настройки сборки, версия, совместимость и ссылки |
| [PACKAGE.md](PACKAGE.md) | Описание дистрибутива и пример использования |
| [test_client.py](tests/test_client.py) | Модульные тесты с подменой HTTP-запросов |
| [LICENSE](LICENSE) | Лицензия MIT |
| [lab2-testpypi.yml](../.github/workflows/lab2-testpypi.yml) | Сборка, тесты и загрузка в TestPyPI |

---

## 4. Тестирование

Из папки `Lab_2`:

```bash
python -m pip install . build twine
python -m unittest discover -s tests -v
python -m build
python -m twine check --strict dist/*
```

| Сценарий | Проверяемый результат |
|---|---|
| Текущая погода и прогноз | Правильные адреса запросов и словари с погодными данными |
| Поиск города | Запрос геокодирования перед запросом погоды, включая название с кириллицей |
| Запрос по координатам | Один запрос без обращения к геокодеру |
| Пустое имя, неверные координаты или отсутствующий ключ | `ValueError` до отправки запроса |
| Город отсутствует, получен ошибочный статус или повреждённый JSON | `OpenWeatherError`. Для HTTP-ошибки сохраняется код статуса |
| Сбой соединения или тайм-аут | `OpenWeatherError` |

Локально 11 тестов прошли на macOS с Python 3.9 и 3.12. Тесты используют
подставные HTTP-ответы. Для запроса к OpenWeather нужен собственный API-ключ.

---

## 5. Публикация

Пакет `vesk-openweather`, версия `0.1.0`. Для загрузки настроен ручной запуск
GitHub Actions с параметром `publish`. Первая загрузка требует привязки
[Trusted Publisher в TestPyPI](https://test.pypi.org/manage/account/publishing/)
к workflow `lab2-testpypi.yml` в репозитории
[veskprogrammer/Programming_3_course](https://github.com/veskprogrammer/Programming_3_course).

---

## 6. Выводы

Из проекта можно собрать wheel для установки через `pip` и sdist для сборки из
исходников. Тесты с подменой запросов проверяют поведение клиента независимо от
доступности OpenWeather и состояния API-ключа.
