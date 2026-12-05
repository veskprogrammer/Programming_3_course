"""Fetch current weather and forecasts using the OpenWeather API."""

import json
import math
import os
from typing import Any, Literal, Optional, Union
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

_API_ROOT = "https://api.openweathermap.org"
Units = Literal["standard", "metric", "imperial"]
Query = dict[str, Union[str, int, float]]


class OpenWeatherError(Exception):
    """The service rejected a request or returned an unusable response."""

    def __init__(self, message: str, *, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class OpenWeatherClient:
    """Get OpenWeather data with an explicit key or OPENWEATHER_API_KEY."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        units: Units = "metric",
        language: str = "en",
        timeout: float = 10.0,
    ) -> None:
        if api_key is None:
            api_key = os.environ.get("OPENWEATHER_API_KEY", "")
        self._api_key = api_key.strip()
        if not self._api_key:
            raise ValueError("Provide api_key or set OPENWEATHER_API_KEY.")
        if units not in ("standard", "metric", "imperial"):
            raise ValueError("units must be standard, metric or imperial.")
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a positive finite number.")
        self._units = units
        self._language = language
        self._timeout = timeout

    def current(self, city: str) -> dict[str, Any]:
        """Return the current weather for a city such as 'London,GB'."""
        latitude, longitude = self._find_coordinates(city)
        return self.current_by_coordinates(latitude, longitude)

    def current_by_coordinates(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Return the current weather for the given latitude and longitude."""
        return self._get_weather("weather", latitude, longitude)

    def forecast(self, city: str) -> dict[str, Any]:
        """Return the five-day forecast in three-hour steps for a city."""
        latitude, longitude = self._find_coordinates(city)
        return self.forecast_by_coordinates(latitude, longitude)

    def forecast_by_coordinates(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Return the five-day forecast in three-hour steps for coordinates."""
        return self._get_weather("forecast", latitude, longitude)

    def _find_coordinates(self, city: str) -> tuple[float, float]:
        city = city.strip()
        if not city:
            raise ValueError("city must not be empty.")
        locations = self._get_json("/geo/1.0/direct", {"q": city, "limit": 1})
        if locations == []:
            raise OpenWeatherError(f"City not found: {city}.")
        try:
            if isinstance(locations, list):
                location = locations[0]
                latitude, longitude = location["lat"], location["lon"]
                self._validate_coordinates(latitude, longitude)
                return latitude, longitude
        except (KeyError, TypeError, ValueError):
            pass
        raise OpenWeatherError("OpenWeather returned invalid geocoding data.")

    @staticmethod
    def _validate_coordinates(latitude: float, longitude: float) -> None:
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Latitude must be within ±90 and longitude within ±180.")

    def _get_weather(
        self, endpoint: str, latitude: float, longitude: float
    ) -> dict[str, Any]:
        self._validate_coordinates(latitude, longitude)
        payload = self._get_json(
            f"/data/2.5/{endpoint}",
            {"lat": latitude, "lon": longitude, "units": self._units, "lang": self._language},
        )
        expected_field = "main" if endpoint == "weather" else "list"
        expected_type = dict if endpoint == "weather" else list
        if not isinstance(payload, dict) or not isinstance(
            payload.get(expected_field), expected_type
        ):
            raise OpenWeatherError("OpenWeather returned invalid weather data.")
        return payload

    def _get_json(self, path: str, params: Query) -> Any:
        query = urlencode({**params, "appid": self._api_key})
        url = f"{_API_ROOT}{path}?{query}"
        try:
            with urlopen(url, timeout=self._timeout) as response:
                return json.load(response)
        except HTTPError as error:
            status = error.code
            error.close()
            raise OpenWeatherError(
                f"OpenWeather returned HTTP {status}.", status_code=status
            ) from None
        except (URLError, OSError):
            raise OpenWeatherError("Could not reach OpenWeather or read its response.") from None
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise OpenWeatherError("OpenWeather returned invalid JSON.") from None
