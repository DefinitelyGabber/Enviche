import unittest
from unittest.mock import patch, MagicMock
import main


class TestEnviche(unittest.TestCase):
    def test_validate_public_ip_valid(self):
        self.assertEqual(main.validate_public_ip(" 8.8.8.8 "), "8.8.8.8")
        self.assertEqual(main.validate_public_ip("2001:4860:4860::8888"), "2001:4860:4860::8888")
        self.assertEqual(main.validate_public_ip(""), "")

    def test_validate_public_ip_invalid_or_private_rejected(self):
        for bad_ip in ("192.168.1.1", "10.0.0.1", "127.0.0.1", "not-an-ip"):
            with self.subTest(ip=bad_ip):
                with self.assertRaises(ValueError):
                    main.validate_public_ip(bad_ip)

    def test_require_https_enforced(self):
        self.assertEqual(main._require_https("https://ipapi.co"), "https://ipapi.co")
        with self.assertRaises(ValueError):
            main._require_https("http://ipapi.co")

    @patch("main.requests.get")
    def test_get_ip_geolocation_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "ip": "8.8.8.8",
            "city": "Mountain View",
            "region": "California",
            "country_name": "United States",
            "latitude": 37.386,
            "longitude": -122.0838,
            "org": "GOOGLE",
            "timezone": "America/Los_Angeles",
        }
        mock_get.return_value = mock_resp

        geo = main.get_ip_geolocation("8.8.8.8")
        self.assertEqual(geo["city"], "Mountain View")
        self.assertEqual(geo["latitude"], 37.386)

    @patch("main.requests.get")
    def test_get_ip_geolocation_fallback_on_rate_limit(self, mock_get):
        rate_limited_resp = MagicMock()
        rate_limited_resp.status_code = 429

        fallback_resp = MagicMock()
        fallback_resp.status_code = 200
        fallback_resp.json.return_value = {
            "success": True,
            "ip": "1.1.1.1",
            "city": "Sydney",
            "region": "New South Wales",
            "country": "Australia",
            "latitude": -33.8688,
            "longitude": 151.2093,
            "connection": {"isp": "Cloudflare, Inc."},
            "timezone": {"id": "Australia/Sydney"},
        }
        mock_get.side_effect = [rate_limited_resp, fallback_resp]

        geo = main.get_ip_geolocation("1.1.1.1")
        self.assertEqual(geo["city"], "Sydney")
        self.assertEqual(geo["isp"], "Cloudflare, Inc.")
        self.assertEqual(geo["timezone"], "Australia/Sydney")

    @patch("main.requests.get")
    def test_get_ip_geolocation_api_error_payload(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"error": True, "reason": "Reserved IP Address"}
        mock_get.return_value = mock_resp

        with self.assertRaises(ValueError):
            main.get_ip_geolocation("8.8.8.8")

    @patch("main.requests.get")
    def test_get_site_weather_clear(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "current": {
                "temperature_2m": 30.2,
                "relative_humidity_2m": 70,
                "wind_speed_10m": 12.5,
                "weather_code": 1,
            }
        }
        mock_get.return_value = mock_resp

        weather = main.get_site_weather(14.5995, 120.9842)
        self.assertEqual(weather["condition"], "Mainly clear")
        self.assertIn("CLEAR FOR PROVISIONING", weather["advisory"])

    @patch("main.requests.get")
    def test_get_site_weather_hold_dispatch(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "current": {
                "temperature_2m": 25.0,
                "relative_humidity_2m": 90,
                "wind_speed_10m": 52.0,
                "weather_code": 95,
            }
        }
        mock_get.return_value = mock_resp

        weather = main.get_site_weather(14.5995, 120.9842)
        self.assertEqual(weather["condition"], "Thunderstorm")
        self.assertIn("HOLD DISPATCH", weather["advisory"])

    @patch("main.requests.get")
    def test_get_site_weather_caution_heat(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "current": {
                "temperature_2m": 40.5,
                "relative_humidity_2m": 45,
                "wind_speed_10m": 8.0,
                "weather_code": 0,
            }
        }
        mock_get.return_value = mock_resp

        weather = main.get_site_weather(14.5995, 120.9842)
        self.assertIn("CAUTION", weather["advisory"])

    @patch("main.requests.post")
    def test_send_webex_summary_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_post.return_value = mock_resp

        geo = {
            "ip": "8.8.8.8",
            "city": "Manila",
            "region": "NCR",
            "country": "Philippines",
            "latitude": 14.5995,
            "longitude": 120.9842,
            "isp": "Sample ISP",
            "timezone": "Asia/Manila",
        }
        weather = {
            "condition": "Clear sky",
            "temperature_c": 31.0,
            "humidity_pct": 65,
            "wind_kmh": 10.0,
            "advisory": "CLEAR FOR PROVISIONING: Safe site conditions.",
        }

        code = main.send_webex_summary(geo, weather, token="dummy_token", room_id="dummy_room")
        self.assertEqual(code, 200)

    def test_send_webex_summary_missing_credentials(self):
        with patch.object(main, "WEBEX_TOKEN", None), patch.object(main, "WEBEX_ROOM_ID", None):
            with self.assertRaises(ValueError):
                main.send_webex_summary({}, {})


if __name__ == "__main__":
    unittest.main()