import unittest
from unittest.mock import patch, MagicMock
import main


class TestEnviche(unittest.TestCase):
    def test_validate_public_ip_valid(self):
        self.assertEqual(main.validate_public_ip(" 8.8.8.8 "), "8.8.8.8")
        self.assertEqual(main.validate_public_ip(""), "")

    def test_validate_public_ip_private_rejected(self):
        with self.assertRaises(ValueError):
            main.validate_public_ip("192.168.1.1")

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
    def test_get_site_weather_success(self, mock_get):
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


if __name__ == "__main__":
    unittest.main()