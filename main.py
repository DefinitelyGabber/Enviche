import ipaddress
import os
import sys
import requests
from dotenv import load_dotenv

# Test Additional Comment

# Load API URLs and Webex credentials from the .env file
load_dotenv()

IPAPI_BASE_URL = os.getenv("IPAPI_BASE_URL", "https://ipapi.co").rstrip("/")
OPEN_METEO_URL = os.getenv("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")
WEBEX_URL = os.getenv("WEBEX_URL", "https://webexapis.com/v1/messages")
WEBEX_TOKEN = os.getenv("WEBEX_TOKEN")
WEBEX_ROOM_ID = os.getenv("WEBEX_ROOM_ID")

# ANSI Terminal Colors (high-contrast for dark terminals)
CYAN = "\033[96m"
WHITE = "\033[97m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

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
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

SEVERE_WEATHER_CODES = (65, 82, 95, 96, 99)

# HTTPS Enforcement
def _require_https(url: str) -> str:
    """Enforce HTTPS transport for all external REST API endpoints."""
    if not url.lower().startswith("https://"):
        raise ValueError(f"Insecure endpoint blocked (HTTPS required): {url}")
    return url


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
    """Query ipapi.co (with ipwho.is fallback on rate limit/5xx) over HTTPS and parse JSON."""
    base_url = _require_https(IPAPI_BASE_URL)
    headers = {"User-Agent": "MultiAPI-Env-Dashboard/1.0"}
    url = f"{base_url}/{ip_address}/json/" if ip_address else f"{base_url}/json/"

    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code == 200:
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

    # Fallback to ipwho.is only on rate limit (429) or upstream server errors (5xx)
    if response.status_code != 429 and response.status_code < 500:
        response.raise_for_status()

    fallback_url = _require_https(
        f"https://ipwho.is/{ip_address}" if ip_address else "https://ipwho.is/"
    )
    fb_resp = requests.get(fallback_url, headers=headers, timeout=10)
    fb_resp.raise_for_status()
    fb_data = fb_resp.json()

    if not fb_data.get("success", True):
        raise ValueError(f"Geolocation error: {fb_data.get('message', 'Unknown error')}")

    connection = fb_data.get("connection") or {}
    tz_info = fb_data.get("timezone") or {}
    return {
        "ip": fb_data.get("ip", "N/A"),
        "city": fb_data.get("city", "Unknown"),
        "region": fb_data.get("region", "Unknown"),
        "country": fb_data.get("country", "Unknown"),
        "latitude": fb_data.get("latitude"),
        "longitude": fb_data.get("longitude"),
        "isp": connection.get("isp") or connection.get("org") or "Unknown ISP",
        "timezone": tz_info.get("id", "UTC") if isinstance(tz_info, dict) else "UTC",
    }


def get_site_weather(latitude: float, longitude: float) -> dict:
    """Query Open-Meteo over HTTPS using coordinates and parse weather JSON."""
    weather_url = _require_https(OPEN_METEO_URL)
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
    }

    response = requests.get(weather_url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    current = data.get("current", {})

    code = current.get("weather_code", -1)
    wind_speed = current.get("wind_speed_10m", 0)
    temp = current.get("temperature_2m", 0)

    if code in SEVERE_WEATHER_CODES or wind_speed > 10:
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


def _row(label: str, value: str, width: int = 76, val_color: str = WHITE) -> str:
    """Format an aligned dashboard row inside clean vertical borders."""
    prefix = f"  {label:<16} : "
    visible_len = len(prefix) + len(value)
    padding = " " * max(1, width - 2 - visible_len)
    return f"{CYAN}│{RESET}{CYAN}{prefix}{RESET}{val_color}{value}{RESET}{padding}{CYAN}│{RESET}"


def display_dashboard(geo: dict, weather: dict) -> None:
    """Render a clean, high-contrast CLI dashboard with auto-sizing borders."""
    rows = [
        ("Target IP", str(geo["ip"]), f"{BOLD}{WHITE}"),
        ("Location", f"{geo['city']}, {geo['region']}, {geo['country']}", WHITE),
        ("Coordinates", f"{geo['latitude']}, {geo['longitude']} ({geo['timezone']})", WHITE),
        ("ISP / Provider", str(geo["isp"]), WHITE),
        ("Condition", str(weather["condition"]), WHITE),
        ("Temperature", f"{weather['temperature_c']} °C", WHITE),
        ("Humidity", f"{weather['humidity_pct']}%", WHITE),
        ("Wind Speed", f"{weather['wind_kmh']} km/h", WHITE),
    ]

    if "HOLD" in weather["advisory"]:
        status_color = f"{BOLD}{RED}"
    elif "CAUTION" in weather["advisory"]:
        status_color = f"{BOLD}{YELLOW}"
    else:
        status_color = f"{BOLD}{GREEN}"

    status_row = ("Status", str(weather["advisory"]), status_color)
    all_rows = rows + [status_row]

    longest_line = max(len(f"  {lbl:<16} : {val}") for lbl, val, _ in all_rows)
    width = max(76, longest_line + 4)

    top = f"{CYAN}┌{'─' * (width - 2)}┐{RESET}"
    mid = f"{CYAN}├{'─' * (width - 2)}┤{RESET}"
    bot = f"{CYAN}└{'─' * (width - 2)}┘{RESET}"

    title = "ENVICHE  |  SITE ENVIRONMENT STATUS REPORT"
    title_pad = " " * (width - 4 - len(title))

    print(f"\n{top}")
    print(f"{CYAN}│{RESET} {BOLD}{WHITE}{title}{RESET}{title_pad} {CYAN}│{RESET}")
    print(mid)
    for lbl, val, col in rows[:4]:
        print(_row(lbl, val, width, col))
    print(mid)
    for lbl, val, col in rows[4:]:
        print(_row(lbl, val, width, col))
    print(mid)
    print(_row(status_row[0], status_row[1], width, status_row[2]))
    print(f"{bot}\n")


def send_webex_summary(geo: dict, weather: dict, token: str = None, room_id: str = None) -> int:
    """Post the site environment status report to a Cisco Webex Teams room over HTTPS."""
    webex_endpoint = _require_https(WEBEX_URL)
    auth_token = token or WEBEX_TOKEN
    target_room = room_id or WEBEX_ROOM_ID
    if not auth_token or not target_room:
        raise ValueError("Missing WEBEX_TOKEN or WEBEX_ROOM_ID in .env file.")

    markdown_msg = (
        f"### Site Environment Status Report\n"
        f"* **Target IP:** `{geo['ip']}` ({geo['isp']})\n"
        f"* **Location:** {geo['city']}, {geo['region']}, {geo['country']} "
        f"(`{geo['latitude']}, {geo['longitude']}` — {geo['timezone']})\n"
        f"* **Condition:** {weather['condition']}\n"
        f"* **Telemetry:** {weather['temperature_c']} °C | {weather['humidity_pct']}% Humidity | {weather['wind_kmh']} km/h Wind\n"
        f"* **Status:** **{weather['advisory']}**"
    )

    headers = {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "roomId": target_room,
        "markdown": markdown_msg,
    }
    response = requests.post(webex_endpoint, json=payload, headers=headers, timeout=10)
    response.raise_for_status()
    return response.status_code


def main():
    os.system("")  # Enable ANSI colors on Windows terminals
    print(f"\n{BOLD}{CYAN}◈ ENVICHE — Multi-API Environment Status Dashboard{RESET}")
    user_ip = input(f"{WHITE}Enter target public IP (or press Enter for current public IP): {RESET}")

    try:
        target_ip = validate_public_ip(user_ip)
        print(f"{CYAN}Fetching site geolocation & meteorological telemetry...{RESET}")
        geo_data = get_ip_geolocation(target_ip)

        if geo_data["latitude"] is None or geo_data["longitude"] is None:
            raise ValueError("Coordinates could not be resolved for this IP.")

        weather_data = get_site_weather(geo_data["latitude"], geo_data["longitude"])
        display_dashboard(geo_data, weather_data)

        send_choice = input(f"{WHITE}Send this report to Webex Teams room? (y/n): {RESET}").strip().lower()
        if send_choice == "y":
            status_code = send_webex_summary(geo_data, weather_data)
            print(f"{BOLD}{GREEN}[SUCCESS]{RESET} {WHITE}Report sent to Webex Teams (HTTP {status_code}).{RESET}\n")

    except ValueError as err:
        print(f"{BOLD}{RED}[Input/Data Error]{RESET} {WHITE}{err}{RESET}")
        sys.exit(1)
    except requests.RequestException as err:
        print(f"{BOLD}{RED}[API/Network Error]{RESET} {WHITE}{err}{RESET}")
        sys.exit(1)


if __name__ == "__main__":
    main()