import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

from vesk_openweather import OpenWeatherClient, OpenWeatherError

CURRENT = {"main": {"temp": 12.5}, "weather": [{"description": "облачно"}]}
FORECAST = {"list": [{"main": {"temp": 13.0}}]}
LOCATION = [{"lat": 59.9343, "lon": 30.3351}]


def response(data):
    return io.BytesIO(json.dumps(data).encode())


class OpenWeatherClientTests(unittest.TestCase):
    def setUp(self):
        self.client = OpenWeatherClient("test-key", language="ru", timeout=3)

    @patch("vesk_openweather.client.urlopen")
    def test_current_by_city(self, fetch):
        fetch.side_effect = [response(LOCATION), response(CURRENT)]
        self.assertEqual(self.client.current(" Санкт-Петербург,RU "), CURRENT)
        geo_request, weather_request = fetch.call_args_list
        geocode = urlsplit(geo_request.args[0])
        weather = urlsplit(weather_request.args[0])
        self.assertEqual(geocode.path, "/geo/1.0/direct")
        self.assertEqual(parse_qs(geocode.query)["q"], ["Санкт-Петербург,RU"])
        self.assertEqual(weather.netloc, "api.openweathermap.org")
        self.assertEqual(weather.scheme, "https")
        self.assertEqual(weather.path, "/data/2.5/weather")
        self.assertEqual(parse_qs(weather.query), {
            "lat": ["59.9343"],
            "lon": ["30.3351"],
            "lang": ["ru"],
            "units": ["metric"],
            "appid": ["test-key"],
        })
        self.assertEqual(weather_request.kwargs["timeout"], 3)

    @patch("vesk_openweather.client.urlopen")
    def test_current_by_coordinates(self, fetch):
        fetch.return_value = response(CURRENT)
        self.assertEqual(self.client.current_by_coordinates(59.9343, 30.3351), CURRENT)
        self.assertEqual(fetch.call_count, 1)

    @patch("vesk_openweather.client.urlopen")
    def test_forecast(self, fetch):
        fetch.side_effect = [response(LOCATION), response(FORECAST)]
        self.assertEqual(self.client.forecast("Saint Petersburg,RU"), FORECAST)
        self.assertEqual(urlsplit(fetch.call_args.args[0]).path, "/data/2.5/forecast")

    @patch("vesk_openweather.client.urlopen")
    def test_forecast_by_coordinates(self, fetch):
        fetch.return_value = response(FORECAST)
        self.assertEqual(self.client.forecast_by_coordinates(59.9343, 30.3351), FORECAST)
        self.assertEqual(fetch.call_count, 1)

    @patch("vesk_openweather.client.urlopen", side_effect=lambda *a, **k: response([]))
    def test_city_not_found(self, fetch):
        with self.assertRaisesRegex(OpenWeatherError, "City not found"):
            self.client.current("Unknown")
        self.assertEqual(fetch.call_count, 1)

    @patch("vesk_openweather.client.urlopen")
    def test_invalid_geocoding(self, fetch):
        for result in (None, [{}], [{"lat": "a", "lon": 0}], [{"lat": 91, "lon": 0}]):
            with self.subTest(result=result):
                fetch.return_value = response(result)
                with self.assertRaisesRegex(OpenWeatherError, "invalid geocoding"):
                    self.client.current("London")

    @patch("vesk_openweather.client.urlopen")
    def test_bad_arguments(self, fetch):
        with self.assertRaises(ValueError):
            self.client.forecast(" ")
        for lat, lon in ((91, 0), (0, 181), (float("nan"), 0)):
            with self.subTest(latitude=lat, longitude=lon):
                with self.assertRaises(ValueError):
                    self.client.current_by_coordinates(lat, lon)
        with self.assertRaises(ValueError):
            OpenWeatherClient("key", timeout=float("inf"))
        with self.assertRaises(ValueError):
            OpenWeatherClient("key", units="celsius")
        fetch.assert_not_called()

    @patch("vesk_openweather.client.urlopen")
    def test_environment_key_and_explicit_key(self, fetch):
        fetch.side_effect = [response(CURRENT), response(CURRENT)]
        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": "env-key"}):
            OpenWeatherClient().current_by_coordinates(0, 0)
            OpenWeatherClient("explicit-key").current_by_coordinates(0, 0)
        keys = [
            parse_qs(urlsplit(call.args[0]).query)["appid"][0]
            for call in fetch.call_args_list
        ]
        self.assertEqual(keys, ["env-key", "explicit-key"])
        with patch.dict(os.environ, clear=True):
            with self.assertRaisesRegex(ValueError, "OPENWEATHER_API_KEY"):
                OpenWeatherClient()

    @patch("vesk_openweather.client.urlopen")
    def test_http_status(self, fetch):
        for status in (401, 429, 500):
            with self.subTest(status=status):
                fetch.side_effect = HTTPError(
                    "https://example.test/?appid=test-key", status, "error", {}, io.BytesIO()
                )
                with self.assertRaises(OpenWeatherError) as raised:
                    self.client.current_by_coordinates(0, 0)
                self.assertEqual(raised.exception.status_code, status)
                self.assertNotIn("test-key", str(raised.exception))

    @patch("vesk_openweather.client.urlopen")
    def test_network_failure(self, fetch):
        for error in (URLError("unavailable"), TimeoutError()):
            with self.subTest(error=error):
                fetch.side_effect = error
                with self.assertRaisesRegex(OpenWeatherError, "Could not reach OpenWeather"):
                    self.client.current_by_coordinates(0, 0)

    @patch("vesk_openweather.client.urlopen")
    def test_invalid_json_and_weather_data(self, fetch):
        for data, message in (
            (b"not-json", "invalid JSON"),
            (b"\xff", "invalid JSON"),
            (b'{"main": null}', "invalid weather data"),
        ):
            with self.subTest(data=data):
                fetch.return_value = io.BytesIO(data)
                with self.assertRaisesRegex(OpenWeatherError, message):
                    self.client.current_by_coordinates(0, 0)


if __name__ == "__main__":
    unittest.main()
