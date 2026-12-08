import ipaddress
import os
import requests
from dotenv import load_dotenv

# Load API URLs from the .env file
load_dotenv()

IPAPI_BASE_URL = os.getenv("IPAPI_BASE_URL", "https://ipapi.co").rstrip("/")
OPEN_METEO_URL = os.getenv("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    51: "Light drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Rain showers",
    95: "Thunderstorm",
}


def validate_public_ip(ip_str: str) -> str:
    """Ensure the input is either blank (auto-detect) or a valid public IP."""
    cleaned = ip_str.strip()
    if not cleaned:
        return ""
    ip_obj = ipaddress.ip_address(cleaned)
    if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved:
        raise ValueError(f"{cleaned} is a private/reserved IP. Please enter a public IP.")
    return cleaned


def get_ip_geolocation(ip_address: str = "") -> dict:
    """Query ipapi.co over HTTPS and parse geolocation JSON."""
    url = f"{IPAPI_BASE_URL}/{ip_address}/json/" if ip_address else f"{IPAPI_BASE_URL}/json/"
    headers = {"User-Agent": "MultiAPI-Env-Dashboard/1.0"}

    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("error"):
        raise ValueError(f"Geolocation error: {data.get('reason', 'Unknown error')}")

    return {
        "ip": data.get("ip", "N/A"),
        "city": data.get("city", "Unknown"),
        "region": data.get("region", "Unknown"),
        "country": data.get("country_name", "Unknown"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "isp": data.get("org", "Unknown ISP"),
        "timezone": data.get("timezone", "UTC"),
    }


def get_site_weather(latitude: float, longitude: float) -> dict:
    """Query Open-Meteo over HTTPS using coordinates and parse weather JSON."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
    }

    response = requests.get(OPEN_METEO_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    current = data.get("current", {})

    code = current.get("weather_code", -1)
    wind_speed = current.get("wind_speed_10m", 0)
    temp = current.get("temperature_2m", 0)

    if code in (65, 95) or wind_speed > 40:
        advisory = "HOLD DISPATCH: Severe weather or high wind at site."
    elif temp > 38:
        advisory = "CAUTION: Extreme heat—verify cooling before provisioning."
    else:
        advisory = "CLEAR FOR PROVISIONING: Safe site conditions."

    return {
        "temperature_c": temp,
        "humidity_pct": current.get("relative_humidity_2m", "N/A"),
        "wind_kmh": wind_speed,
        "condition": WEATHER_CODES.get(code, f"Weather Code {code}"),
        "advisory": advisory,
    }


def display_dashboard(geo: dict, weather: dict) -> None:
    """Print the parsed site environment status report to the CLI."""
    print("\n=== SITE ENVIRONMENT STATUS REPORT ===")
    print(f"Target IP      : {geo['ip']}")
    print(f"Location       : {geo['city']}, {geo['region']}, {geo['country']}")
    print(f"Coordinates    : {geo['latitude']}, {geo['longitude']} ({geo['timezone']})")
    print(f"ISP / Provider : {geo['isp']}")
    print("--------------------------------------")
    print(f"Condition      : {weather['condition']}")
    print(f"Temperature    : {weather['temperature_c']} °C")
    print(f"Humidity       : {weather['humidity_pct']}%")
    print(f"Wind Speed     : {weather['wind_kmh']} km/h")
    print(f"Status         : {weather['advisory']}")
    print("======================================\n")


def main():
    print("--- Multi-API Environment Status Dashboard ---")
    user_ip = input("Enter target public IP (or press Enter for current public IP): ")

    try:
        target_ip = validate_public_ip(user_ip)
        geo_data = get_ip_geolocation(target_ip)

        if geo_data["latitude"] is None or geo_data["longitude"] is None:
            raise ValueError("Coordinates could not be resolved for this IP.")

        weather_data = get_site_weather(geo_data["latitude"], geo_data["longitude"])
        display_dashboard(geo_data, weather_data)

    except ValueError as err:
        print(f"[Input/Data Error] {err}")
    except requests.RequestException as err:
        print(f"[API/Network Error] {err}")


if __name__ == "__main__":
    main()