# Enviche — Multi-API Environment Status Dashboard

Enviche is a Python-based Command Line Interface (CLI) tool that correlates IP geolocation (`ipapi.co`) and real-time meteorological telemetry (`OpenWeatherMap`) over HTTPS to evaluate physical site conditions prior to network provisioning, dispatching automated Markdown status alerts to **Cisco Webex Teams** and running automated unit tests via **Jenkins**.

## Repository Structure
- `main.py` — Core CLI dashboard, REST API integrations, readiness threshold evaluator, and Webex alert dispatcher.
- `test_main.py` — Automated `unittest` suite with mocked HTTP responses for CI/CD verification.
- `Jenkinsfile` — Declarative Jenkins pipeline for automated checkout, dependency installation, and unit testing.
- `requirements.txt` — Python package dependencies (`requests`, `python-dotenv`).
- `.env.example` — Environment variable template for API keys and tokens.

## Setup & Usage

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/DefinitelyGabber/Enviche.git](https://github.com/DefinitelyGabber/Enviche.git)
   cd Enviche
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your Cisco Webex credentials:
   ```bash
   cp .env.example .env
   ```
   *(On Windows Command Prompt, use `copy .env.example .env`)*

   | Variable | Description |
   | --- | --- |
   | `IPAPI_BASE_URL` | Primary IP geolocation endpoint (`https://ipapi.co`) |
   | `OPEN_METEO_URL` | Meteorological telemetry endpoint (`https://api.open-meteo.com/v1/forecast`) |
   | `WEBEX_TOKEN` | Your Cisco Webex bot Bearer token |
   | `WEBEX_ROOM_ID` | Target Cisco Webex Teams room/space ID |

5. **Run the dashboard:**
   ```bash
   python main.py
   ```
   Enter a public IPv4 or IPv6 address (or leave blank for automatic lookup). Private, loopback, and reserved addresses are rejected automatically. After viewing the correlated geolocation, weather metrics, and provisioning status (`CLEAR FOR PROVISIONING`, `CAUTION`, or `HOLD DISPATCH`), enter `y` when prompted to dispatch the Markdown summary to Cisco Webex Teams.

## Testing & CI/CD

- **Run syntax checks and unit tests locally:**
  ```bash
  python -m py_compile main.py test_main.py
  python -m unittest test_main.py -v
  ```

- **Jenkins Pipeline (`Jenkinsfile`):**
  Monitors the `main` branch (via SCM polling or webhook triggers) and executes four sequential stages:
  1. `Checkout Repository` — Fetches the latest repository source code via `checkout scm`.
  2. `Install Dependencies` — Installs packages from `requirements.txt`.
  3. `Syntax Verification` — Runs `python -m py_compile main.py test_main.py`.
  4. `Run Python Unit Tests` — Runs `python -m unittest test_main.py -v`.

## Integrated REST APIs

- **ipapi.co** — Primary public IPv4/IPv6 geolocation service (`https://ipapi.co`).
- **ipwho.is** — Automated fallback geolocation service triggered on rate limits (HTTP 429) or server errors (HTTP 5xx) (`https://ipwho.is`).
- **Open-Meteo** — Open-access meteorological telemetry API returning real-time temperature, humidity, wind speed, and WMO weather codes (`https://api.open-meteo.com/v1/forecast`).
- **Cisco Webex Messages API** — ChatOps notification endpoint for posting site status reports (`https://webexapis.com/v1/messages`).
