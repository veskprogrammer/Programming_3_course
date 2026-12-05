# vesk-openweather

Python-клиент для получения текущей погоды и прогноза OpenWeather. Требуется
Python 3.9 или новее. Пакет использует стандартную библиотеку Python.

[Исходный код и отчёт на GitHub](https://github.com/veskprogrammer/Programming_3_course/tree/main/Lab_2)

## Установка

```bash
python -m pip install --index-url https://test.pypi.org/simple/ vesk-openweather
```

Получите [ключ OpenWeather](https://home.openweathermap.org/api_keys) и задайте его
в переменной окружения `OPENWEATHER_API_KEY` или передайте в `OpenWeatherClient(api_key=...)`.

## Пример

```python
from vesk_openweather import OpenWeatherClient, OpenWeatherError

client = OpenWeatherClient(units="metric", language="ru")

try:
    weather = client.current("Saint Petersburg,RU")
    print(f"{weather['main']['temp']} °C, {weather['weather'][0]['description']}")

    forecast = client.forecast_by_coordinates(59.9343, 30.3351)
    for entry in forecast["list"][:3]:
        print(entry["dt_txt"], entry["main"]["temp"])
except OpenWeatherError as error:
    print(error)
```

| Метод | Результат |
|---|---|
| `current(city)` | Текущая погода по названию города |
| `current_by_coordinates(latitude, longitude)` | Текущая погода по координатам |
| `forecast(city)` | Прогноз на пять дней с шагом три часа по названию города |
| `forecast_by_coordinates(latitude, longitude)` | Тот же прогноз по координатам |

Методы возвращают словари из JSON OpenWeather. Для неоднозначных названий укажите
код страны, например `London,GB`. `units` принимает `metric` (°C по умолчанию),
`standard` (K) или `imperial` (°F). `timeout` задаёт тайм-аут в секундах
(по умолчанию 10). При HTTP-ошибке код ответа доступен в `error.status_code`.

Лицензия MIT.
